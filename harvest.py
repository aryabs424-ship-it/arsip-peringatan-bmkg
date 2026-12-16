"""
Pemanen arsip peringatan dini cuaca BMKG.

Umpan di https://www.bmkg.go.id/alerts/nowcast/id berbentuk RSS 2.0 dan hanya
memuat peringatan yang sedang berlaku. Tiap item RSS menunjuk ke satu berkas
peringatan tersendiri yang memuat field lengkapnya. Jadi pemanenan dilakukan
dua langkah: ambil RSS, lalu unduh tiap berkas peringatan yang belum pernah
tersimpan.

Tidak memakai pustaka pihak ketiga. Cukup Python 3.9 atau lebih baru.
"""

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

# ---------------------------------------------------------------- pengaturan

INDEX_URL = "https://www.bmkg.go.id/alerts/nowcast/id"

CONTACT = os.environ.get("CONTACT_URL", "https://github.com/aryabs424-ship-it/arsip-peringatan-bmkg")
# Identitas ini dikirim ke BMKG di tiap permintaan, supaya jelas siapa yang
# mengambil data dan untuk apa. Sengaja memakai alamat repositori, bukan surel:
# repositori ini publik, dan alamat surel di tempat publik akan dipanen robot
# spam. Dari halaman repositori, siapa pun di BMKG bisa menghubungi pemiliknya.
# Kalau suatu saat perlu surel, isi rahasia CONTACT_URL di pengaturan Actions.
USER_AGENT = ("meteomind-warning-archive/0.1 "
              "(arsip riset peringatan dini cuaca Indonesia; kontak: {})".format(CONTACT))

DATA = "data"
DIR_RSS = os.path.join(DATA, "rss")
DIR_ALERTS = os.path.join(DATA, "alerts")
DIR_LOG = os.path.join(DATA, "log")
SEEN_FILE = os.path.join(DATA, "seen.txt")

TIMEOUT = 30          # detik
PAUSE = 1.0           # jeda antar unduhan berkas peringatan, detik
MAX_NEW_PER_RUN = 60  # pembatas aman supaya satu run tidak membanjiri server


# ------------------------------------------------------------------- bantuan

def now_utc():
    return datetime.now(timezone.utc)


def fetch(url, retries=1):
    """Unduh satu alamat. Mengembalikan (status, bytes). Mencoba ulang sekali."""
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""
        except Exception as e:
            last = e
            if attempt < retries:
                time.sleep(3)
    raise last


def ensure(path):
    os.makedirs(path, exist_ok=True)


def load_seen():
    if not os.path.exists(SEEN_FILE):
        return set()
    with open(SEEN_FILE, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def append_seen(names):
    ensure(DATA)
    with open(SEEN_FILE, "a", encoding="utf-8") as f:
        for n in names:
            f.write(n + "\n")


def last_rss_hash():
    p = os.path.join(DATA, "rss_last_hash.txt")
    if os.path.exists(p):
        return open(p, "r", encoding="utf-8").read().strip()
    return ""


def save_rss_hash(h):
    ensure(DATA)
    with open(os.path.join(DATA, "rss_last_hash.txt"), "w", encoding="utf-8") as f:
        f.write(h)


# --------------------------------------------------------------------- utama

def main():
    started = now_utc()
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    daypath = started.strftime("%Y/%m/%d")

    record = {
        "run_utc": started.isoformat(),
        "index_status": None,
        "n_items": 0,
        "n_new": 0,
        "n_failed": 0,
        "rss_saved": False,
        "errors": [],
    }

    # 1. Ambil indeks RSS.
    try:
        status, body = fetch(INDEX_URL)
        record["index_status"] = status
    except Exception as e:
        record["errors"].append("indeks: {}: {}".format(type(e).__name__, e))
        write_log(record, started)
        print("GAGAL mengambil indeks:", record["errors"][-1])
        return 1

    if status != 200 or not body:
        record["errors"].append("indeks membalas status {}".format(status))
        write_log(record, started)
        print("Indeks membalas status", status)
        return 1

    # 2. Simpan salinan RSS hanya kalau isinya berubah, supaya repositori
    #    tidak membengkak oleh salinan yang sama berulang ulang.
    h = hashlib.sha256(body).hexdigest()
    if h != last_rss_hash():
        out = os.path.join(DIR_RSS, daypath)
        ensure(out)
        with open(os.path.join(out, "rss-{}.xml".format(stamp)), "wb") as f:
            f.write(body)
        save_rss_hash(h)
        record["rss_saved"] = True

    # 3. Baca tiap item dan unduh berkas peringatannya kalau belum ada.
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        record["errors"].append("RSS tidak bisa dibaca: {}".format(e))
        write_log(record, started)
        print("RSS tidak bisa dibaca:", e)
        return 1

    items = root.findall("./channel/item")
    record["n_items"] = len(items)

    seen = load_seen()
    newly = []

    for item in items:
        link = (item.findtext("link") or "").strip()
        guid = (item.findtext("guid") or "").strip()
        if not link:
            continue

        name = link.rstrip("/").split("/")[-1]
        if not name.endswith(".xml"):
            name = name + ".xml"
        if name in seen:
            continue
        if len(newly) >= MAX_NEW_PER_RUN:
            record["errors"].append("pembatas {} berkas per run tercapai".format(MAX_NEW_PER_RUN))
            break

        try:
            st, raw = fetch(link)
        except Exception as e:
            record["n_failed"] += 1
            record["errors"].append("{}: {}".format(name, type(e).__name__))
            continue

        if st != 200 or not raw:
            record["n_failed"] += 1
            record["errors"].append("{}: status {}".format(name, st))
            continue

        out = os.path.join(DIR_ALERTS, daypath)
        ensure(out)
        with open(os.path.join(out, name), "wb") as f:
            f.write(raw)

        # Catatan kecil di samping tiap berkas, supaya nomor pengenal resmi
        # dan waktu pengambilannya tidak hilang.
        with open(os.path.join(out, name + ".meta.json"), "w", encoding="utf-8") as f:
            json.dump(
                {
                    "guid": guid,
                    "link": link,
                    "title": (item.findtext("title") or "").strip(),
                    "pubDate": (item.findtext("pubDate") or "").strip(),
                    "fetched_utc": now_utc().isoformat(),
                },
                f, ensure_ascii=False, indent=1,
            )

        newly.append(name)
        time.sleep(PAUSE)

    if newly:
        append_seen(newly)
    record["n_new"] = len(newly)
    record["duration_s"] = round((now_utc() - started).total_seconds(), 1)

    write_log(record, started)
    print("Selesai. item={} baru={} gagal={}".format(
        record["n_items"], record["n_new"], record["n_failed"]))
    return 0


def write_log(record, started):
    """Satu baris per run. Inilah sumber kolom kelengkapan panen nanti.

    Tanpa catatan ini kamu tidak bisa membedakan 'tidak ada peringatan'
    dari 'pemanen sedang mati', dan seluruh angka verifikasi jadi meragukan.
    """
    ensure(DIR_LOG)
    path = os.path.join(DIR_LOG, started.strftime("%Y-%m") + ".ndjson")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())
