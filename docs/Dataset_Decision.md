# Dataset Decision — Indonesia Housing Market Intelligence Platform

Dasar: file yang benar-benar diunduh dan diperiksa pada 2026-11-14/15. Skala: **A** layak, **B** layak dengan catatan, **C** tidak layak untuk kebutuhan utama, **D** belum terverifikasi.

---

## 1. Dataset utama untuk analisis regional (harga)

| Peran | Dataset | Alasan | Skor |
|---|---|---|---|
| Utama | **BI SHPR / IHPR Primer** (`shpr_series_2026Q3.xlsx` + arsip `shpr_series_2025Q3.xlsx`) | Indeks resmi triwulanan; 18 kota x 3 tipe + agregat nasional; 0 missing, 0 duplikat kunci; pertumbuhan konsisten dengan indeks (maks 0,012 pp); URL ZIP stabil per triwulan sehingga ingestion otomatis | B |
| Pendukung cakupan | **BPS IHPP 2025** (PDF + 2 tabel statistik JSON) | Cakupan 58 kab/kota di 36 provinsi, menggantikan cakupan 18 kota. Catatan: tahunan sejak 2020 (sebelumnya triwulanan), basis Maret 2019=100, konstruktor berbeda dari IHPR, bobot agunan berubah 2018 -> 2022 pada 2023 | B |
| Pendukung volume | **BP Tapera SUP-002 (provinsi) & SUP-003 (kabupaten)** | Satu-satunya sumber supply resmi: stok unit terdaftar beserta status, total 3.390.002 unit, lisensi CC-BY-4.0 | B |

Aturan main: IHPR dan IHPP tidak boleh dijumlahkan atau dip plot pada satu sumbu indeks. Tampilkan terpisah dengan label konstruktor, tahun dasar, dan frekuensi.

## 2. Dataset utama untuk kondisi perumahan

| Peran | Dataset | Alasan | Skor |
|---|---|---|---|
| Utama | **BPS Statistik Perumahan 2026** (PDF 292 hlm) | Backlog 1 (belum memiliki rumah) dan backlog 2 (milik sendiri tapi tidak layak huni) per provinsi dan kab/kota; observasi 2025 & 2026; ambang kelayakan 7,2 m2 per kapita | B |
| Pendukung | **BPS Indikator Perumahan dan Kesehatan Lingkungan 2025** | Backlog 1 per provinsi 2023-2025, memberi deret waktu 3 tahun | B |
| Pendukung | **Tabel statistik BPS**: hunian layak per kab/kota (514 baris), luas lantai minimal 7,2 m2 per kapita (514), akses sanitasi layak (39), air minum layak (3), status kepemilikan bangunan (39), proporsi milik dan sewa kontrak (35 x 2), pengeluaran per kapita (553) | Sudah di-decode ke tabel long (`data/processed/bps_tables/`) | B |

## 3. Prediksi harga rumah individual

**Belum ada dataset resmi yang memenuhi syarat. Status: D (belum terverifikasi) untuk target harga per properti.**

Fakta yang relevan:

- Kuesioner SHPP (Lampiran 2 publikasi IHPP 2025) menunjukkan BPS memang\emph{mengumpulkan} data level properti: nama perumahan, alamat, jenis properti, nama dan alamat pengembang, luas lahan proyek, harga tanah per m2, harga kelebihan tanah per m2, aksesibilitas, jumlah unit, dan status kelayakan. Sumber: `data/processed/ihpp_shpp_questionnaire_fields.csv`.
- Data mikro SHPP sendiri **tidak dipublikasikan** sebagai unduhan gratis; aksesnya melalui permintaan data mikro BPS. Status D.
- SHPR dan IHPP hanya memuat indeks, bukan harga per unit. Keduanya tidak bisa menjadi label.
- Sumber listing pihak ketiga (Kaggle, Hugging Face, portal listing) **ditolak** sebagai sumber utama: tidak dapat ditelusuri ke penerbit resmi, lisensi dan definisi harga tidak jelas, serta berisiko scraping melanggar ketentuan situs.

Konsekuensi untuk roadmap:

1. Output prediksi harga individual **tidak diklaim** sampai ada sumber harga per unit yang legal dan terlacak.
2. Sementara itu, fitur makro tetap bisa dipakai: indeks kota per triwulan, YoY kota, tren regional, backlog dan hunian layak per wilayah.
3. Bila sumber data mikro BPS diperoleh, kandidat label: harga tanah per m2 dan harga per m2 pada level proyek, digabung dengan SUP-001 Tapera (nama perumahan + pengembang + lokasi + tipe) sebagai kunci pencocokan.

## 4. Dataset yang ditolak atau tidak dipakai

| Dataset / kandidat | Alasan | Status |
|---|---|---|
| Bulk link BI `shpr.zip` sebagai sumber ingestion primer | Tidak diperbarui sejak 2025-11-06 (tertinggal 4 triwulan); hanya dipakai sebagai arsip untuk memulihkan 2018Q1-Q4 | D sebagai sumber primer |
| Tabel indeks IHPP per kab/kota dari publikasi PDF | Tabel 5-6 tidak ada sebagai teks di PDF (hanya grafik nasional); halaman statistik-table hanya mengembalikan tahun terbaru | D |
| BPS Web API (`webapi.bps.go.id`) untuk seri multi-tahun | Memerlukan API key; pendaftaran lewat SSO PST BPS belum dilakukan dan tidak bisa diuji otomatis | D |
| Entri `data.go.id` untuk SUP-007 | JS-only, API publik menolak (HTTP 405); kanal resmi `opendata.tapera.go.id` sudah lengkap sehingga tidak perlu | D |
| Dataset FLPP-001..020 (realisasi KPR BP Tapera) | Ada di katalog, belum diunduh; adalah realisasi pembiayaan, bukan supply; masuk BACKLOG penugasan berikutnya | D |
| Kaggle / Hugging Face / dataset listing pihak ketiga | Tidak memenuhi syarat sumber utama pada master prompt; provenance, lisensi, dan definisi harga tidak dapat dipertanggungjawabkan | C |

## 5. Kebutuhan dataset tambahan (masih terbuka)

1. **Harga per unit individual** (asking price) yang legal dan terlacak, atau akses data mikro SHPP BPS. Tanpa ini fitur prediksi harga individual dan affordability index absolut tidak dikerjakan.
2. **API key BPS** untuk seri multi-tahun (IHPP, backlog per tahun) dan tabel backlog per kabupaten/kota.
3. **Master wilayah BPS** (kode dan nama wilayah) untuk join: Tapera hanya menyimpan nama wilayah, tanpa kode.
4. **Nilai transaksi** (bukan asking price) untuk memvalidasi indeks harga. Saat ini semua indikator bersifat indikatif.
5. **Data supply per proyek dengan atribut harga** untuk menghubungkan supply Tapera dengan pergerakan indeks harga.

## 6. Rekomendasi langkah development berikutnya

1. Bangun Silver untuk empat sumber inti: SHPR, IHPP, backlog BPS, supply Tapera; dengan `dim_wilayah` (kode BPS) sebagai spine.
2. Tetapkan definisi stok Tapera (event-time) dan validasi terhadap total 3.390.002 unit sebelum dipakai.
3. Bangun Gold: `fact_price_index`, `fact_supply_status`, `fact_backlog`, plus dimensi wilayah dan periode.
4. Bangun pipeline ADF: Web/Linked Service untuk BI dan Tapera, Web + token/cookie untuk BPS, Bronze tanpa modifikasi dengan checksum.
5. Model: forecast indeks harga (national dan 18 kota, model global/hierarkis) dan dashboard 6 widget; backlog dan supply masuk sebagai panel kedua.
6. Prediksi harga individual dan affordability index ditahan sampai butir 1 dan 5 pada daftar kebutuhan terpenuhi.
