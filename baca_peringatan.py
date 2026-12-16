#!/usr/bin/env python3
"""
Mengubah tumpukan berkas peringatan CAP hasil panen jadi dua tabel datar.

    data/alerts/**/*_alert.xml   ->   data/tabel/peringatan.csv
                                      data/tabel/poligon.csv

peringatan.csv  : satu baris per wilayah yang diperingatkan.
                  Ini tabel utama, yang nanti dijodohkan dengan kejadian.
poligon.csv     : satu baris per poligon, dalam format WKT,
                  supaya bisa langsung dibuka di QGIS atau GeoPandas.

Hanya pustaka bawaan Python. Tidak perlu pasang apa-apa.
Jalankan: python3 baca_peringatan.py
"""

import csv
import glob
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

NS = {"c": "urn:oasis:names:tc:emergency:cap:1.2"}
AKAR = os.path.dirname(os.path.abspath(__file__))
SUMBER = os.path.join(AKAR, "data", "alerts")
KELUARAN = os.path.join(AKAR, "data", "tabel")

KOLOM = [
    "identifier",      # nomor pengenal unik peringatan dari BMKG
    "berkas",          # nama berkas asal, supaya bisa dilacak balik
    "sent",            # waktu peringatan diterbitkan, apa adanya dari BMKG
    "effective",       # waktu peringatan mulai berlaku
    "expires",         # waktu peringatan berakhir
    "sent_utc",        # ketiganya diseragamkan ke UTC agar bisa dibandingkan
    "effective_utc",
    "expires_utc",
    "jeda_menit",      # dari diterbitkan sampai mulai berlaku. Ini "lead time"
    "durasi_menit",    # lama peringatan berlaku
    "status",          # Actual, Exercise, Test. Hanya Actual yang dipakai
    "msg_type",        # Alert, Update, Cancel
    "scope",
    "bahasa",
    "kategori",        # Met, Geo, Safety, dan sebagainya
    "event",           # jenis cuaca yang diperingatkan
    "event_code",      # kode jenis cuaca dari BMKG
    "urgency",         # Immediate, Expected, Future
    "severity",        # Extreme, Severe, Moderate, Minor
    "certainty",       # Observed, Likely, Possible
    "headline",
    "area_desc",       # nama wilayah yang diperingatkan
    "n_poligon",       # berapa poligon untuk wilayah ini
    "lintang_min",     # kotak pembatas wilayah, untuk saringan awal yang cepat
    "lintang_maks",
    "bujur_min",
    "bujur_maks",
    "geocode",         # kode wilayah administratif, kalau disertakan
    "web",
]

KOLOM_POLIGON = ["identifier", "area_desc", "urutan", "n_titik", "wkt"]


def ke_utc(teks):
    """Ubah waktu CAP jadi UTC. Kembalikan None kalau tidak terbaca."""
    if not teks:
        return None
    try:
        t = datetime.fromisoformat(teks.strip())
    except ValueError:
        return None
    if t.tzinfo is None:
        return None          # tanpa zona waktu, tidak bisa dipakai. Jangan ditebak.
    return t.astimezone(timezone.utc)


def selisih_menit(awal, akhir):
    if awal is None or akhir is None:
        return ""
    return round((akhir - awal).total_seconds() / 60, 1)


def urai_poligon(teks):
    """CAP menulis poligon sebagai 'lintang,bujur lintang,bujur ...'.

    WKT menulisnya terbalik, 'bujur lintang', jadi urutannya ditukar di sini.
    Itu sumber kesalahan yang paling sering pada data CAP.
    """
    titik = []
    for pasangan in teks.split():
        if "," not in pasangan:
            continue
        try:
            lat, lon = (float(x) for x in pasangan.split(",")[:2])
        except ValueError:
            continue
        titik.append((lat, lon))
    return titik


def wkt_dari(titik):
    if len(titik) < 4:
        return ""
    if titik[0] != titik[-1]:
        titik = titik + [titik[0]]        # WKT menuntut cincin tertutup
    isi = ", ".join("%.6f %.6f" % (lon, lat) for lat, lon in titik)
    return "POLYGON ((%s))" % isi


def teks(simpul, jalur):
    nilai = simpul.findtext(jalur, namespaces=NS)
    return nilai.strip() if nilai else ""


def baca_satu(path):
    """Kembalikan (baris_peringatan, baris_poligon) dari satu berkas."""
    baris, poligon = [], []
    try:
        akar = ET.parse(path).getroot()
    except ET.ParseError as e:
        print("  lewati %s: XML rusak (%s)" % (os.path.basename(path), e),
              file=sys.stderr)
        return baris, poligon

    identifier = teks(akar, "c:identifier")
    sent = teks(akar, "c:sent")
    sent_utc = ke_utc(sent)
    umum = {
        "identifier": identifier,
        "berkas": os.path.relpath(path, AKAR),
        "sent": sent,
        "sent_utc": sent_utc.isoformat() if sent_utc else "",
        "status": teks(akar, "c:status"),
        "msg_type": teks(akar, "c:msgType"),
        "scope": teks(akar, "c:scope"),
    }

    # Satu peringatan bisa punya beberapa blok info, misalnya satu per bahasa,
    # dan tiap blok info bisa menyebut beberapa wilayah.
    for info in akar.findall("c:info", NS):
        effective = teks(info, "c:effective")
        expires = teks(info, "c:expires")
        eff_utc, exp_utc = ke_utc(effective), ke_utc(expires)

        kode = ""
        for ec in info.findall("c:eventCode", NS):
            if teks(ec, "c:value"):
                kode = teks(ec, "c:value")
                break

        inti = dict(umum)
        inti.update({
            "effective": effective,
            "expires": expires,
            "effective_utc": eff_utc.isoformat() if eff_utc else "",
            "expires_utc": exp_utc.isoformat() if exp_utc else "",
            "jeda_menit": selisih_menit(sent_utc, eff_utc),
            "durasi_menit": selisih_menit(eff_utc, exp_utc),
            "bahasa": teks(info, "c:language"),
            "kategori": teks(info, "c:category"),
            "event": teks(info, "c:event"),
            "event_code": kode,
            "urgency": teks(info, "c:urgency"),
            "severity": teks(info, "c:severity"),
            "certainty": teks(info, "c:certainty"),
            "headline": teks(info, "c:headline"),
            "web": teks(info, "c:web"),
        })

        wilayah = info.findall("c:area", NS)
        if not wilayah:
            baris.append(dict(inti, area_desc="", n_poligon=0))
            continue

        for area in wilayah:
            nama = teks(area, "c:areaDesc")
            kodewil = []
            for gc in area.findall("c:geocode", NS):
                n, v = teks(gc, "c:valueName"), teks(gc, "c:value")
                if v:
                    kodewil.append("%s=%s" % (n, v) if n else v)

            semua_titik, n_pol = [], 0
            for simpul in area.findall("c:polygon", NS):
                titik = urai_poligon(simpul.text or "")
                if not titik:
                    continue
                n_pol += 1
                semua_titik.extend(titik)
                w = wkt_dari(titik)
                if w:
                    poligon.append({
                        "identifier": identifier,
                        "area_desc": nama,
                        "urutan": n_pol,
                        "n_titik": len(titik),
                        "wkt": w,
                    })

            kotak = {}
            if semua_titik:
                lats = [p[0] for p in semua_titik]
                lons = [p[1] for p in semua_titik]
                kotak = {
                    "lintang_min": round(min(lats), 6),
                    "lintang_maks": round(max(lats), 6),
                    "bujur_min": round(min(lons), 6),
                    "bujur_maks": round(max(lons), 6),
                }

            baris.append(dict(inti, area_desc=nama, n_poligon=n_pol,
                              geocode="; ".join(kodewil), **kotak))

    return baris, poligon


def main():
    berkas = sorted(glob.glob(os.path.join(SUMBER, "**", "*_alert.xml"),
                              recursive=True))
    if not berkas:
        print("Tidak ada berkas peringatan di %s. Jalankan pemanen dulu." % SUMBER)
        return 0

    semua, semua_poligon = [], []
    for path in berkas:
        b, p = baca_satu(path)
        semua.extend(b)
        semua_poligon.extend(p)

    os.makedirs(KELUARAN, exist_ok=True)
    jalur_utama = os.path.join(KELUARAN, "peringatan.csv")
    jalur_poligon = os.path.join(KELUARAN, "poligon.csv")

    # Urut berdasar waktu terbit supaya selisih antar versi mudah dibaca.
    semua.sort(key=lambda r: (r.get("sent_utc") or "", r.get("identifier") or "",
                              r.get("area_desc") or ""))

    with open(jalur_utama, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM, extrasaction="ignore")
        w.writeheader()
        for r in semua:
            w.writerow({k: r.get(k, "") for k in KOLOM})

    with open(jalur_poligon, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM_POLIGON)
        w.writeheader()
        w.writerows(semua_poligon)

    # Ringkasan singkat, supaya log GitHub Actions langsung bisa dibaca.
    tanpa_poligon = sum(1 for r in semua if not r.get("n_poligon"))
    jeda = [r["jeda_menit"] for r in semua if r.get("jeda_menit") != ""]
    print("berkas peringatan : %d" % len(berkas))
    print("baris wilayah     : %d" % len(semua))
    print("baris poligon     : %d" % len(semua_poligon))
    print("wilayah tanpa poligon: %d" % tanpa_poligon)
    if jeda:
        print("jeda terbit sampai berlaku (menit): min %.0f  maks %.0f"
              % (min(jeda), max(jeda)))
    print("ditulis: %s" % os.path.relpath(jalur_utama, AKAR))
    print("ditulis: %s" % os.path.relpath(jalur_poligon, AKAR))
    return 0


if __name__ == "__main__":
    sys.exit(main())
