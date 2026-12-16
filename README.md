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
4. Buka tab Actions, pilih alur kerja Panen peringatan BMKG, lalu klik
   Run workflow sekali untuk mencoba.
5. Periksa folder `data` setelah beberapa menit.

Tidak ada rahasia yang perlu diisi. Pemanen mengirim identitas berisi alamat
repositori ini ke BMKG pada tiap permintaan, supaya jelas siapa yang mengambil
data dan untuk apa. Sengaja bukan alamat surel: repositori ini publik, dan
alamat surel di tempat publik akan dipanen robot spam. Dari halaman repositori,
siapa pun di BMKG bisa menghubungi pemiliknya. Kalau suatu saat kamu memang mau
memakai surel, isi rahasia `CONTACT_URL` di Settings, Secrets and variables,
Actions.

Jalankan di komputer sendiri untuk mencoba cepat:

```
python3 harvest.py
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

Jeda satu jam bukan selera, tetapi diukur dari data. Dari 21 peringatan nyata
pada 16 Desember 2026, umur peringatan di umpan, yaitu sejak diterbitkan sampai
kedaluwarsa, paling pendek 72 menit, mediannya 150 menit, dan paling panjang
231 menit. Dengan jeda 60 menit tidak ada satu pun peringatan yang terlewat
sama sekali, dan hanya sekitar 4 persen yang cuma sempat terlihat satu kali.

Jangan dilonggarkan sampai 90 menit atau lebih. Pada sampel itu sebagian
peringatan sudah mulai terlewat, dan peringatan yang terlewat akan tercatat
seolah tidak pernah ada, sehingga angka tidak ada peringatan di katalog jadi
menyesatkan.

Angka 72 menit itu batas bawah yang diketahui sejauh ini. Ukur ulang setelah
arsip beberapa minggu terkumpul, dan percepat jedanya kalau ternyata ada
peringatan yang lebih pendek dari itu.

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


## Tabel hasil bacaan

Berkas peringatan dari BMKG berbentuk CAP, yaitu XML standar internasional untuk
peringatan dini. Bentuk itu lengkap tapi tidak enak dibaca dan tidak bisa
langsung dibuka di Excel atau pandas. Karena itu `baca_peringatan.py` mengubahnya
jadi dua tabel, dan tabel ini ikut diperbarui tiap jam oleh otomasi yang sama.

`data/tabel/peringatan.csv` berisi satu baris untuk tiap wilayah yang
diperingatkan. Ini tabel utama yang nanti dijodohkan dengan data kejadian.
Dua kolom yang paling penting untuk verifikasi:

- `jeda_menit`, selisih antara peringatan diterbitkan dan cuacanya mulai
  berlaku. Inilah waktu yang dipunyai orang untuk bertindak.
- `durasi_menit`, lama peringatan berlaku.

`data/tabel/poligon.csv` berisi satu baris untuk tiap poligon wilayah, dalam
format WKT, supaya bisa langsung dibuka di QGIS atau dibaca GeoPandas tanpa
diolah lagi.

Catatan teknis yang mudah terlewat: CAP menulis koordinat sebagai
`lintang,bujur`, sedangkan WKT menulisnya terbalik sebagai `bujur lintang`.
Pembaca ini sudah menukar urutannya. Kalau suatu saat poligonnya tampak
terlempar ke tempat yang salah di peta, bagian itu yang pertama perlu dicek.

Waktu disimpan dua kali: apa adanya dari BMKG beserta zona waktunya, dan versi
yang sudah diseragamkan ke UTC. Yang kedua dipakai untuk membandingkan antar
wilayah, karena Indonesia punya tiga zona waktu dan membandingkan jam lokal
begitu saja akan salah.

Jalankan sendiri kapan saja:

    python3 baca_peringatan.py

## Catatan tentang berkas log

`data/log/*.ndjson` hanya boleh berisi catatan panen yang benar benar berjalan
dari GitHub Actions. Jangan memasukkan hasil percobaan dari komputer pribadi
atau dari jaringan yang tidak bisa menjangkau BMKG. Baris log yang gagal karena
jaringan setempat akan terbaca seolah pemanennya sempat mati, padahal tidak,
dan itu merusak satu satunya cara membedakan "memang tidak ada peringatan" dari
"pemanen sedang tidak jalan". Perbedaan itulah yang membuat arsip ini bisa
dipakai untuk verifikasi.

Untuk mencoba di komputer sendiri tanpa mengotori log, salin dulu repositorinya
ke folder lain, atau kembalikan berkas lognya dengan `git checkout data/log`
sesudah mencoba.
