# RPPS — RAM Price Prediction System

TugasBesar ML RB RPP

# Daftar Anggota Kelompok

| No | Nama Mahasiswa | NIM |
|---:|---|---|
| 1 | Aditya Kristian Novalino | 124140079
| 2 | Dzaky Faris Al Faqih | 124140077 |
| 3 | Erhan Kurniawan | 1241400217 |
| 4 | Feldy | 124140083 |
| 5 | Jhon Kevin H. Tambun | 124140073 |

## Web RPPS — RAM Price Prediction System

Tampilan web Flask untuk tugas besar Machine Learning. Satu model final akan dipilih oleh tim notebook setelah membandingkan Linear Regression dan Random Forest. Model tersebut belum dihubungkan. Panel hasil tidak memakai harga contoh atau prediksi sementara.

## Menjalankan

Dari folder repo (Python 3 diperlukan):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe application.py
```

Buka http://127.0.0.1:5000 dan biarkan terminal berjalan. Jika `.venv` sudah ada dan Flask sudah terpasang, cukup jalankan perintah terakhir.

## Struktur

- `application.py`: menjalankan aplikasi Flask.
- `webapp/__init__.py`: factory aplikasi Flask.
- `webapp/routes.py`: route halaman, kategori CSV, dan validasi input.
- `webapp/templates/index.html`: form dan satu panel estimasi dalam USD serta IDR.
- `webapp/static/css/style.css`: tampilan gelap dan layout responsif.
- `webapp/static/images/ram-hero.webp`: gambar pembuka RAM.
- `data/ram_pricing_intelligence_2026.csv`: dataset mentah, 2.899 listing pada salinan saat ini.

## Persiapan integrasi

Sumber: [E-Commerce RAM Pricing Intelligence 2026](https://www.kaggle.com/datasets/kanchana1990/e-commerce-ram-pricing-intelligence-2026/data).

Target yang disiapkan adalah `price` (harga listing), bukan peramalan harga di masa depan. Form memakai kandidat fitur produk: `ram_generation`, `brand`, `capacity_gb`, `bus_speed_mhz`, `condition`, `unit_type`, dan `is_bulk_server`. Fitur final harus disepakati setelah eksperimen model.

Pilihan kategori diambil langsung dari CSV. Label kondisi dan paket diterjemahkan untuk tampilan, sedangkan nilai yang dikirim tetap memakai kategori asli. Nama merek mentah masih memiliki variasi seperti `G. SKILL` dan `G.SKILL`; normalisasi harus konsisten pada pipeline pelatihan dan prediksi. Kolom `type` juga masih mengandung nilai tidak konsisten sehingga belum dimasukkan ke form.

Saat model tersedia, simpan pipeline preprocessing beserta model, tetapkan skema fitur, lalu gunakan input tervalidasi untuk menghasilkan satu prediksi dari model terpilih melalui `webapp/services/prediction.py`. Fungsi `predict_price_usd` mengembalikan `None` selama model belum tersedia. Jangan gunakan `price` atau harga pembanding `wasPrice` sebagai input pengguna untuk memprediksi harga. Kontrak integrasi web mengharapkan hasil harga dalam USD. Tim notebook harus memastikan mata uang target dan membalik transformasi target (misalnya log) sebelum mengembalikan harga. CSV tidak memiliki kolom mata uang.

Mengirim form saat ini mempertahankan input di halaman dan menampilkan pemberitahuan bahwa model belum terhubung. Tidak ada penyimpanan ke database.

## Kurs USD ke rupiah

Web menampilkan satu harga dari model dalam USD dan hasil konversinya dalam IDR (bukan dua model). Kurs diambil di server menggunakan API Frankfurter `https://api.frankfurter.dev/v2/rate/USD/IDR`, tanpa API key atau dependensi tambahan. Hanya pasangan mata uang yang dikirim ke penyedia kurs.

Kurs ini adalah kurs referensi terbaru yang tersedia, bukan harga pasar yang berubah setiap detik. Tanggal dari API ditampilkan di samping kurs. Cache berlaku satu jam per proses server; layanan memeriksa kurs lagi pada permintaan halaman berikutnya setelah cache habis. Ini tidak memakai polling otomatis saat halaman dibiarkan terbuka.

Jika API gagal, kurs terakhir dapat dipakai maksimal 72 jam sejak diambil dengan pemberitahuan di halaman. Jika belum ada cache atau cache terlalu lama, hasil USD tetap dapat ditampilkan sementara konversi IDR tidak tersedia. Timeout jaringan empat detik, percobaan ulang diberi jeda satu menit. Cache berada di memori dan hilang saat server restart.

Dokumentasi penyedia: https://frankfurter.dev/.

## Pemeriksaan kategori dan panduan pengguna

Form memakai nilai kategori asli CSV, dengan label bahasa Indonesia. Bantuan berupa elemen HTML `details` / `summary` yang tertutup secara default dan berada di bawah area form/hasil, di luar elemen form. Tidak memerlukan JavaScript.

Pemeriksaan salinan CSV (2.899 baris): DDR3 = 2, DDR4 = 1.387, DDR5 = 1.510. Dua contoh DDR3 adalah SK Hynix 32GB (4 x 8GB) 1600 MHz dan Lenovo 4GB PC3-12800 DDR3. DDR3 tetap ditampilkan selama masih terdapat pada data; keputusan dukungan model final harus mempertimbangkan kelangkaan sampelnya.

Kondisi: New = 1.560, Used = 859, Open box = 454, Excellent - Refurbished = 13, Very Good - Refurbished = 3, For parts or not working = 10. Paket: Single = 1.898, Dual Kit = 844, Bulk = 157. Penjelasan kondisi merujuk ke panduan kategori eBay, bukan jaminan kondisi produk dari RPPS: https://www.ebay.com/help/selling/listings/creating-managing-listings/item-conditions?id=4765.

Catatan data yang perlu ditangani tim notebook: 36 nilai kapasitas dan 627 nilai kecepatan kosong/tidak positif. `is_bulk_server` tidak dapat disamakan dengan `unit_type`: 126 listing Bulk ditandai 0, sedangkan 184 Single ditandai 1. Definisi penanda harus dikonfirmasi dan dibersihkan sebelum dipakai untuk prediksi. Form tidak mengklaim memeriksa kompatibilitas hardware.

## Kemudahan pengisian form

- **Isi contoh**: memakai spesifikasi listing Corsair DDR4 16 GB (2 x 8 GB), 3200, New, Dual Kit, is_bulk_server=0 yang memang ada di CSV. Tidak mengambil harga listing sebagai prediksi.
- **Kosongkan**: menghapus seluruh input, termasuk input yang sudah pernah dikirim.
- **Cari merek**: ketik nama merek dan pilih dari daftar saran yang tersaring. Daftar dapat dipilih dengan klik atau tombol panah dan Enter; tanpa JavaScript memakai saran bawaan browser. Backend tetap memvalidasi nilai terhadap kategori asli dataset; variasi merek belum dinormalisasi sebelum pipeline final disepakati.
- **Ringkasan**: generasi, merek, kapasitas, kecepatan, kondisi, jenis paket dan penanda bulk/server ditampilkan di panel hasil. JavaScript memperbaruinya saat input berubah, dan menghapus harga sebelumnya agar tidak dikaitkan dengan spesifikasi baru.
- Tombol contoh/kosongkan tetap bekerja lewat Flask tanpa JavaScript. Tanpa JavaScript, ringkasan diperbarui setelah form dikirim.

## Kontrak input sementara untuk tim notebook

Belum merupakan kesepakatan fitur final. Satu fungsi `predict_price_usd(features)` disiapkan menerima contoh berikut:

```python
{
    "ram_generation": "DDR4",  # string kategori asli CSV
    "brand": "Corsair",        # string kategori asli CSV
    "capacity_gb": 16.0,       # float, kapasitas total paket
    "bus_speed_mhz": 3200.0,   # float, mengikuti kolom CSV
    "condition": "New",        # string kategori asli CSV
    "unit_type": "Dual Kit",   # string kategori asli CSV
    "is_bulk_server": 0,       # integer 0/1, definisi perlu diperiksa tim
}
```

Sebelum integrasi, tim perlu memastikan skema fitur, daftar kategori setelah pembersihan, satu pipeline yang dipilih, serta satuan target USD. Pipeline harus memuat preprocessing yang sama seperti pelatihan. Nilai kembalian berupa satu angka harga USD yang tidak negatif dan bukan NaN/infinity, setelah membalik transformasi target jika digunakan. Fungsi masih mengembalikan `None` selama artefak belum tersedia. Konversi rupiah dikerjakan terpisah menggunakan layanan kurs.

## Status pengiriman, validasi, dan riwayat

Form menampilkan pesan kesalahan di bawah kolom terkait. Dengan JavaScript aktif, input diperiksa sebelum dikirim; server tetap memeriksa ulang semua kolom. Setelah input valid dikirim, tombol berubah menjadi Menghitung dan dinonaktifkan sampai halaman hasil dimuat. Navigasi kembali browser mengaktifkan tombol lagi.

Riwayat memakai localStorage browser dengan kunci `rpps-predictions-v1`, maksimal lima hasil berhasil. Setiap hasil berisi spesifikasi, estimasi USD/IDR, waktu prediksi dan tanggal kurs. Tidak ada akun atau database. Riwayat bisa dihapus melalui tombol Hapus riwayat; tombol Gunakan lagi hanya mengisi form, dan pengguna perlu menghitung ulang untuk mendapat estimasi dengan kurs terbaru yang tersedia.

Form tidak menyimpan input invalid atau status model belum tersedia sebagai prediksi. Saat model belum terhubung, riwayat tetap kosong. Jika penyimpanan browser diblokir, form dan hasil tetap dapat digunakan; riwayat tidak dijamin tersimpan setelah halaman ditutup. Tanpa JavaScript, form tetap bekerja dengan validasi server, sedangkan indikator loading dan riwayat tidak aktif.
