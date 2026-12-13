# TugasBesar ML RB RPP

# Daftar Anggota Kelompok

| No | Nama Mahasiswa | NIM |
|---:|---|---|
| 1 | Aditya Kristian Novalino | 124140079
| 2 | Dzaky Faris Al Faqih | 124140077 |
| 3 | Erhan Kurniawan | 124140217 |
| 4 | Feldy | 124140083 |
| 5 | Jhon Kevin H. Tambun | 124140073 |

# Prediksi Harga RAM (RAM Pricing Intelligence) — Tugas Besar Machine Learning

Proyek ini merupakan Tugas Besar mata kuliah Machine Learning (Kelas RB - Kelompok RPP) yang bertujuan membangun model regresi untuk memprediksi harga memori RAM berdasarkan spesifikasi teknis dan data pasar tahun 2026, sekaligus menyajikannya dalam bentuk aplikasi web interaktif.

---

## Fitur Utama

* **Eksplorasi & Pembersihan Data (EDA & Preprocessing):** Analisis distribusi spesifikasi dan harga RAM dari dataset pasar tahun 2026.
* **Pemodelan Machine Learning:** Perbandingan performa algoritma regresi, meliputi **Linear Regression** dan **Random Forest Regression**.
* **Aplikasi Web Interaktif:** Antarmuka pengguna berbasis web untuk memasukkan spesifikasi RAM dan mendapatkan estimasi harga secara langsung, dilengkapi fitur konversi mata uang.

---

## Struktur Proyek

```text
TugasBesar-MachineLearning-RB-RPP-main/
├── artifacts/
│   └── models/                  # Direktori penyimpanan model terlatih (.pkl / .joblib)
├── data/
│   ├── ram_pricing_intelligence_2026.csv  # Dataset mentah harga RAM 2026
│   └── ram_pricing_Cleaned.csv            # Dataset bersih hasil preprocessing
├── notebooks/
│   ├── 01_exploratory_data_analysis.ipynb     # Analisis data eksploratif (EDA)
│   ├── 02_data_preprocessing.ipynb            # Pembersihan data & feature engineering
│   ├── 03_linear_regression.ipynb             # Eksperimen model Linear Regression
│   ├── 04_random_forest_regression1.ipynb     # Eksperimen model Random Forest Regression
│   └── 05_model_evaluation.ipynb              # Evaluasi dan perbandingan akhir model
├── webapp/
│   ├── services/
│   │   ├── currency.py          # Layanan konversi mata uang
│   │   └── prediction.py        # Layanan pemuatan model & inferensi prediksi
│   ├── static/
│   │   ├── css/style.css        # Styling antarmuka web
│   │   ├── images/ram-hero.webp # Aset gambar
│   │   └── js/form.js           # Logika interaksi form pada frontend
│   ├── templates/
│   │   └── index.html           # Halaman utama aplikasi web
│   ├── __init__.py              # Inisialisasi aplikasi web (Flask/FastAPI)
│   └── routes.py                # Definisi endpoint dan routing web
├── tests/                       # Direktori pengujian (unit/integration tests)
├── application.py               # Entry point untuk menjalankan server aplikasi web
├── requirements.txt             # Daftar dependensi library Python
└── README.md                    # Dokumentasi proyek
```

## Menjalankan Web App

Jalankan perintah berikut dari folder utama proyek.

```powershell
### Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python application.py

### macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python application.py
```

## Preprocessing dan Melatih Ulang Model

Jika dataset mentah berubah, jalankan perintah berikut dari folder utama proyek. Proses ini memperbarui dataset bersih, mengevaluasi Linear Regression dan Random Forest dengan 5-fold validation yang mengelompokkan spesifikasi identik, lalu menyimpan ulang kedua artefak model.

```powershell
python -m modeling.train_models
```

Judul yang menyebut jumlah keping secara eksplisit, seperti `8GBx3`, dipakai untuk menghitung kapasitas total dan jenis paket. Judul dengan beberapa pilihan paket dikeluarkan dari data latih sampai diperiksa manual; daftarnya ada di `artifacts/reports/packaging_review.csv`.
