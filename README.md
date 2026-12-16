# Arsip peringatan dini cuaca BMKG

Merekam peringatan dini cuaca BMKG setiap jam, supaya ada arsipnya.

Umpan resmi BMKG hanya menampilkan peringatan yang **sedang berlaku**. Begitu
kedaluwarsa, peringatan itu hilang dari umpan dan tidak bisa diambil lagi.
Repositori ini menyimpannya sebelum hilang.

Sumber: <https://www.bmkg.go.id/alerts/nowcast/id>, umpan RSS yang mencantumkan
`copyright: public domain` pada bagian channel.

## Cara memasang

1. Buat repositori baru di GitHub.
2. Taruh `harvest.py` di akar repositori.
3. Taruh `harvest.yml` di `.github/workflows/harvest.yml`.
4. Buka Settings, lalu Secrets and variables, lalu Actions, lalu buat rahasia
   bernama `CONTACT_EMAIL` berisi alamat surel kamu. Ini dipakai sebagai
   identitas jujur pada tiap permintaan.
5. Buka tab Actions, pilih alur kerja Panen peringatan BMKG, lalu klik
   Run workflow sekali untuk mencoba.
6. Periksa folder `data` setelah beberapa menit.

Jalankan di komputer sendiri untuk mencoba cepat:

```
CONTACT_EMAIL=email@kamu.id python harvest.py
```

## Isi folder data

```
data/
  rss/YYYY/MM/DD/rss-<waktu>.xml     salinan indeks, hanya disimpan kalau isinya berubah
  alerts/YYYY/MM/DD/<nama>.xml       berkas peringatan lengkap, inilah isi sebenarnya
  alerts/YYYY/MM/DD/<nama>.meta.json nomor pengenal resmi dan waktu pengambilan
  log/YYYY-MM.ndjson                 satu baris per run
  seen.txt                           daftar berkas yang sudah pernah diambil
  rss_last_hash.txt                  sidik isi indeks terakhir
```

## Kenapa ada dua langkah

Umpan di alamat itu berbentuk RSS 2.0 dan **tidak** memuat field CAP. Tidak ada
waktu berlaku, tidak ada poligon wilayah, tidak ada tingkat keparahan. Semua itu
ada di berkas peringatan tersendiri yang ditunjuk oleh tiap item RSS.

Jadi pemanen mengambil RSS dulu, lalu mengunduh tiap berkas peringatan yang
belum pernah tersimpan. Kalau hanya RSS yang disimpan, bagian yang justru
dibutuhkan untuk verifikasi hilang.

## Berkas log adalah bagian terpenting

`data/log/YYYY-MM.ndjson` mencatat satu baris per run, berisi waktu nyata,
status jawaban server, jumlah item, jumlah berkas baru, dan daftar kesalahan.

Catatan ini yang nanti membedakan **tidak ada peringatan** dari **pemanen
sedang mati**. Tanpa itu, sebuah kejadian bisa keliru dicap tidak diperingatkan
padahal peringatannya ada, cuma tidak sempat terekam. Jangan pernah menghapus
berkas log.

## Batasan yang perlu diketahui sejak awal

Jeda satu jam bukan selera, tetapi diukur dari data. Dari 7 peringatan nyata
pada 16 Desember 2026, umur terpendek di umpan 125 menit, median 150 menit,
terpanjang 185 menit. Jeda 60 menit membuat tiap peringatan terlihat minimal
dua kali sebelum kedaluwarsa.

Jangan dilonggarkan sampai 2 jam atau lebih. Pada sampel itu tidak ada satu pun
peringatan yang masih terlihat dua kali, dan sebagian sudah terlewat sama
sekali, sehingga angka tidak ada peringatan di katalog jadi menyesatkan. Ukur
ulang angka ini setelah arsip beberapa minggu terkumpul.

Bebannya sangat ringan. BMKG mengizinkan 60 permintaan per menit per alamat IP,
sedangkan pemanen ini hanya 24 permintaan indeks per hari.

Jadwal di GitHub Actions bersifat upaya terbaik, bukan jam pasti. Run bisa
tertunda beberapa menit saat server sibuk, dan sesekali terlewat. Karena itu log
mencatat waktu nyata, bukan waktu jadwal, sehingga celahnya bisa diukur dan
dilaporkan dengan jujur.

Alur kerja terjadwal otomatis dimatikan GitHub kalau repositori tidak ada
kegiatan selama 60 hari. Repositori ini aman dari itu karena tiap run yang
menemukan data baru membuat commit, jadi selalu ada kegiatan.

Repositori publik berarti arsipnya terbuka untuk siapa saja. Itu memang
tujuannya, tetapi putuskan dengan sadar sebelum menekan tombol.

Pemanen memberi jeda satu detik antar unduhan dan membatasi 60 berkas baru per
run. Jangan dipercepat. Kalau alamat IP diblokir karena dianggap membanjiri
server, proyek ini berhenti bukan karena izin tetapi karena teknis.

## Atribusi

Data peringatan berasal dari Badan Meteorologi, Klimatologi, dan Geofisika
(BMKG). Cantumkan ini di tiap keluaran turunan.
