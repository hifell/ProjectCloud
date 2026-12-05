# Audit Summary - Indonesia Housing Market Intelligence Platform

Generated: 2026-11-30T02:51:57+00:00 | pipeline: `scripts/discover_sources.py` -> `download_datasets.py` -> `inspect_datasets.py` -> `audit_data_quality.py` -> `generate_reports.py`

## 1. Ringkasan pekerjaan

- 33 file dataset resmi disimpan di `data/raw/` tanpa modifikasi isi.
- 3 institusi terlibat: BP Tapera, BPS, Bank Indonesia.
- 85 temuan kualitas tercatat di `data/audit/quality_report.xlsx`.
- Semua klasifikasi kelayakan memakai skala A/B/C/D dengan alasan objektif per dataset.
- Lapisan Silver (Spark + Delta Lake) sudah dibangun: 17 tabel di `data/silver/`, master geografi + mapping wilayah, validasi otomatis. Laporan: `data/silver/validation/silver_validation_summary.md` dan `docs/Silver_Final_Assessment.md`.

## 2. Sumber resmi yang berhasil ditemukan

| Institusi | Halaman resmi | Status |
|---|---|---|
| Bank Indonesia | https://www.bi.go.id/id/publikasi/laporan/Pages/SHPR_Tw_III_2026.aspx | VERIFIED |
| Bank Indonesia | https://www.bi.go.id/id/publikasi/laporan/default.aspx?Kategori=survei%20harga%20properti%20residensial%20di%20pasar%20primer&Periode= | VERIFIED |
| Bank Indonesia | https://www.bi.go.id/id/publikasi/laporan/default.aspx?Kategori=survei%20harga%20properti%20residensial%20di%20pasar%20primer&Periode= | VERIFIED |
| Bank Indonesia | https://www.bi.go.id/id/publikasi/laporan/Pages/SHPR_Tw_III_2026.aspx | VERIFIED |
| Bank Indonesia | https://www.bi.go.id/id/statistik/Metadata/Survei/Documents/3-Metadata-SHPR-2022.pdf | VERIFIED |
| BPS | https://www.bps.go.id/id/publication/2026/08/31/777a9ca5c6cfd2a1d8626198/statistik-perumah-2026.html | VERIFIED |
| BPS | https://www.bps.go.id/id/publication/2025/12/12/e73efd3b09f4c257ef30cbef/indikator-perumah-dan-kesehatan-lingkungan-2025.html | VERIFIED |
| BPS | https://www.bps.go.id/id/publication/2025/10/10/b37dd4fb6b1727f8cf3c0271/statistik-kesejahteraan-rakyat-2025.html | VERIFIED |
| BPS | https://www.bps.go.id/id/publication/2025/12/30/7f0654d2e93cbdf636093218/indeks-harga-properti-perumahan-2025.html | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MjY5OSMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MTI0MSMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MjU0NyMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MjU0OSMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MjgzMSMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/NDE2IzI=/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MTU1NiMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MTI2NyMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/MjAxOCMy/ | VERIFIED |
| BPS | https://www.bps.go.id/id/statistics-table/2/ODQ5IzI=/ | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-001-data-supply-perumahan-fe08 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-001-data-supply-perumahan-fe08 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-002-data-supply-perumahan-berdasarkan-provinsi-13dc | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-002-data-supply-perumahan-berdasarkan-provinsi-13dc | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-003-data-supply-perumahan-berdasarkan-kabupaten-d439 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-003-data-supply-perumahan-berdasarkan-kabupaten-d439 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-004-data-supply-per abrieron-berdasarkan-asosiasi-f300 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-004-data-supply-per abrieron-berdasarkan-asosiasi-f300 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-005-data-supply-perumahan-berdasarkan-pengembang-0104 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-005-data-supply-perumahan-berdasarkan-pengembang-0104 | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-006-data-supply-perumahan-berdasarkan-perumahan-f57b | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-006-data-supply-perumahan-berdasarkan-perumahan-f57b | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-007-data-supupply-perumah-berdasarkan-tipe-rumah-4c4a | VERIFIED |
| BP Tapera | https://opendata.tapera.go.id/dataset/sup-007-data-supupply-perumah-berdasarkan-tipe-rumah-4c4a | VERIFIED |

## 3. Dataset yang berhasil diunduh

| Dataset | Institusi | Format | File | Baris x Kolom | Periode | Cakupan |
|---|---|---|---|---|---|---|
| Survei Harga Properti Residensial di Pasar Primer Triwulan III 2026 (laporan) | Bank Indonesia | PDF | SHPR_Tw_III_2026.pdf | - x - | 2026Q3..2026Q3 | Nasional + 18 kota |
| Bulk ZIP SHPR (tautan legacy di halaman laporan) - arsip | Bank Indonesia | ZIP | bi_legacy_shpr.zip | - x - | 2018Q1 (nasional); 2022Q2 (kota)..2025Q3 | 18 kota + agregat nasional |
| Metadata Survei Harga Properti Residensial (SHPR) | Bank Indonesia | PDF | bi_shpr_metadata_2022.pdf | - x - | -..Desember 2022 (status update metadata) | 18 kota |
| Data Series SHPR Primer BI Triwulan III 2025 (2018=100) - arsip bulk lama | Bank Indonesia | XLSX | shpr_series_2025Q3.xlsx | 1188.0 x 5.0 | 2018Q1 (nasional); 2022Q2 (kota)..2025Q3 | 18 kota + agregat nasional |
| Data Series Survei Harga Properti Residensial di Pasar Primer Triwulan III 2026 | Bank Indonesia | XLSX | shpr_series_2026Q3.xlsx | 1492.0 x 5.0 | 2019Q1 (nasional); 2022Q2 (kota)..2026Q3 | 18 kota + agregat nasional |
| SUP-001 Data Supply Perumahan | BP Tapera | CSV | sup-001_data-supply-perumahan.csv | 274825.0 x 18.0 | 2020-06..2026-11 | Nasional (38 provinsi, 457 kab/kota, 2.571 kecamatan, 33.889 perumahan, 14.624 pengembang) |
| SUP-001 Data Supply Perumahan | BP Tapera | XLSX | sup-001_data-supply-perumahan.xlsx | - x - | 2020-06..2026-11 | Nasional (38 provinsi, 457 kab/kota, 2.571 kecamatan, 33.889 perumahan, 14.624 pengembang) |
| SUP-002 Data Supply Perumahan Berdasarkan Provinsi | BP Tapera | CSV | sup-002_data-supply-perumahan-provinsi.csv | 38.0 x 11.0 | Kumulatif..24 Agt 2026 | 38 provinsi |
| SUP-002 Data Supply Perumahan Berdasarkan Provinsi | BP Tapera | XLSX | sup-002_data-supply-perumahan-provinsi.xlsx | - x - | Kumulatif..24 Agt 2026 | 38 provinsi |
| SUP-003 Data Supply Perumahan Berdasarkan Kabupaten | BP Tapera | CSV | sup-003_data-supply-perumahan-kabupaten.csv | 457.0 x 11.0 | Kumulatif..24 Agt 2026 | 457 kabupaten/kota |
| SUP-003 Data Supply Perumahan Berdasarkan Kabupaten | BP Tapera | XLSX | sup-003_data-supply-perumahan-kabupaten.xlsx | - x - | Kumulatif..24 Agt 2026 | 457 kabupaten/kota |
| SUP-004 Data Supply Perumahan Berdasarkan Asosiasi | BP Tapera | CSV | sup-004_data-supply-perumahan-asosiasi.csv | 22.0 x 11.0 | Kumulatif..24 Agt 2026 | 22 asosiasi pengembang |
| SUP-004 Data Supply Perumahan Berdasarkan Asosiasi | BP Tapera | XLSX | sup-004_data-supply-perumahan-asosiasi.xlsx | - x - | Kumulatif..24 Agt 2026 | 22 asosiasi pengembang |
| SUP-005 Data Supply Perumahan Berdasarkan Pengembang | BP Tapera | CSV | sup-005_data-supply-perumah-pengembang.csv | 14625.0 x 11.0 | Kumulatif..24 Agt 2026 | 14.624 pengembang |
| SUP-005 Data Supply Perumahan Berdasarkan Pengembang | BP Tapera | XLSX | sup-005_data-supply-perumah-pengembang.xlsx | - x - | Kumulatif..24 Agt 2026 | 14.624 pengembang |
| SUP-006 Data Supply Perumahan Berdasarkan Perumahan | BP Tapera | CSV | sup-006_data-supply-perumah-perumah.csv | 273679.0 x 12.0 | 2020-06..2026-11 | 33.889 nama perumahan |
| SUP-006 Data Supply Perumahan Berdasarkan Perumahan | BP Tapera | XLSX | sup-006_data-supply-perumah-perumahan.xlsx | - x - | 2020-06..2026-11 | 33.889 nama perumahan |
| SUP-007 Data Supply Perumahan Berdasarkan Tipe Rumah | BP Tapera | CSV | sup-007_data-supply-perumah-tipe-rumah.csv | 147.0 x 12.0 | 2020-06..2026-11 | Nasional, tipeRumah: tapak & susun |
| SUP-007 Data Supply Perumahan Berdasarkan Tipe Rumah | BP Tapera | XLSX | sup-007_data-supply-perumah-tipe-rumah.xlsx | - x - | 2020-06..2026-11 | Nasional, tipeRumah: tapak & susun |
| Indeks Harga Properti Perumahan 2025 | BPS | PDF | bps_ihpp_2025.pdf | - x - | 2025..2025 | 58 kabupaten/kota, 36 provinsi |
| Indikator Perumahan dan Kesehatan Lingkungan 2025 | BPS | PDF | bps_indikator_perumahan_kesehatan_lingkungan_2025.pdf | - x - | 2023..2025 | Nasional dan provinsi |
| Statistik Kesejahteraan Rakyat 2025 | BPS | PDF | bps_statistik_kesejahteraan_rakyat_2025.pdf | - x - | 2025..2025 | Nasional, provinsi, kabupaten/kota |
| Statistik Perumahan 2026 (backlog kepemilikan & backlog kelayakhunian) | BPS | PDF | bps_statistik_perumah_2026.pdf | - x - | 2025..2026 | Nasional, 38 provinsi, 514 kabupaten/kota |
| 11.1.1.(a) Persentase Rumah Tangga yang Memiliki Akses Terhadap Hunian Yang Layak Menurut Kabupaten/Kota | BPS | JSON (BPS Statistics Table payload) | hunian_layak_per_kabupaten_kota_persen.json | 514.0 x 6.0 | 2025..2025 | 514 kabupaten/kota |
| 11.1.1.(a) Persentase Rumah Tangga yang Memiliki Akses Terhadap Hunian Yang Layak Menurut Provinsi | BPS | JSON (BPS Statistics Table payload) | hunian_layak_per_provinsi_persen.json | 39.0 x 6.0 | 2025..2025 | 39 provinsi |
| Indeks Harga Properti Perumahan (IHPP) (Maret 2019=100) Menurut Jenis Properti | BPS | JSON (BPS Statistics Table payload) | ihpp_indeks_harga_properti_perumah_2019_100_jenis_properti.json | 3.0 x 6.0 | 2019..2025 | 3 jenis properti (indeks, bukan harga rupiah) |
| Pertumbuhan Indeks Harga Properti Perumahan (IHPP) (Tahun ke Tahun) (Maret 2019=100) Menurut Jenis Properti | BPS | JSON (BPS Statistics Table payload) | ihpp_pertumbuhan_yoy_2019_100_jenis_properti.json | 3.0 x 6.0 | 2019..2025 | 3 jenis properti (pertumbuhan YoY) |
| Persentase Rumah Tangga yang Tinggal di Bangunan Tempat Tinggal dengan luas lantai lebih dari sama dengan 7.2 m2 per kapita menurut Kabupaten/Kota | BPS | JSON (BPS Statistics Table payload) | luas_lantai_ge7_2_m2_per_kapita_per_kabupaten_kota.json | 514.0 x 6.0 | 2025..2025 | 514 kabupaten/kota |
| [Metode Baru] Pengeluaran per Kapita Disesuaikan | BPS | JSON (BPS Statistics Table payload) | pengeluaran_per_kapita_disesuaikan_metode_baru.json | 553.0 x 6.0 | 2026..2026 | 553 observasi lintas 579 kategori wilayah |
| Persentase Rumah Tangga Yang Memiliki Akses Terhadap Layanan Sumber Air Minum Layak Dan Berkelanjutan (40% Bawah), Menurut Daerah Tempat Tinggal | BPS | JSON (BPS Statistics Table payload) | proporsi_akses_air_minum_layak_bersustainable_40_bawah.json | 3.0 x 6.0 | 2019..2019 | 3 daerah tempat tinggal |
| Proporsi Rumah Tangga Yang Memiliki Akses Terhadap Layanan Sanitasi Layak | BPS | JSON (BPS Statistics Table payload) | proporsi_akses_layanan_sanitasi_layak.json | 39.0 x 6.0 | 2025..2025 | 39 provinsi |
| Proporsi rumah tangga dengan status kepemilikan rumah milik dan sewa/kontrak menurut provinsi | BPS | JSON (BPS Statistics Table payload) | proporsi_status_kepemilikan_milik_dan_sewa_kontrak_per_provinsi.json | 70.0 x 6.0 | 2023..2023 | 39 provinsi x 2 status kepemilikan |
| Persentase Rumah Tangga menurut Provinsi dan Status Kepemilikan Bangunan Tempat Tinggal yang Ditempati Milik Sendiri | BPS | JSON (BPS Statistics Table payload) | status_kepemilikan_bangunan_milik_sendiri_per_provinsi.json | 39.0 x 6.0 | 2025..2025 | 39 provinsi |

## 4. Dataset yang gagal diunduh / belum terverifikasi


Kandidat resmi yang **belum terverifikasi / belum diunduh**:

- **BPS Web API** (`webapi.bps.go.id`) - memerlukan API key; pendaftaran lewat SSO PST BPS belum dilakukan sehingga tidak bisa diuji otomatis. Tanpa ini seri multi tahun (IHPP, backlog per tahun) hanya tersedia satu tahun.
- **BPS FLPP-001..020** (realisasi KPR BP Tapera) - ada di katalog `opendata.tapera.go.id`, belum diunduh; masuk backlog penugasan berikutnya.
- **Entri `data.go.id` untuk SUP-007** - situs JS-only dan API publik menolak (HTTP 405); kanal resmi `opendata.tapera.go.id` sudah lengkap sehingga tidak diperlukan.
- **Tabel indeks IHPP per kabupaten/kota** - tidak ada di publikasi PDF (hanya grafik nasional) dan halaman statistik-table hanya mengembalikan tahun terbaru.
- **Data harga per properti individual** - belum ada sumber resmi yang bisa diunduh; lihat bagian 10.

## 5. Isi dan struktur masing-masing dataset

### Survei Harga Properti Residensial di Pasar Primer Triwulan III 2026 (laporan)

- Institusi: Bank Indonesia | format: PDF | struktur: 
- Periode observasi: 2026Q3 s.d. 2026Q3 | frekuensi: Triwulanan
- Cakupan geografis: Nasional + 18 kota
- Lisensi/ketentuan: Tidak ada lisensi data terbuka eksplisit; footer '© Bank Indonesia'
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Bulk ZIP SHPR (tautan legacy di halaman laporan) - arsip

- Institusi: Bank Indonesia | format: ZIP | struktur: 
- Periode observasi: 2018Q1 (nasional); 2022Q2 (kota) s.d. 2025Q3 | frekuensi: Triwulanan
- Cakupan geografis: 18 kota + agregat nasional
- Lisensi/ketentuan: sama dengan shpr_series_2026q3
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Metadata Survei Harga Properti Residensial (SHPR)

- Institusi: Bank Indonesia | format: PDF | struktur: 
- Periode observasi: - s.d. Desember 2022 (status update metadata) | frekuensi: Tidak berlaku
- Cakupan geografis: 18 kota
- Lisensi/ketentuan: Tidak ada lisensi data terbuka eksplisit
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Data Series SHPR Primer BI Triwulan III 2025 (2018=100) - arsip bulk lama

- Institusi: Bank Indonesia | format: XLSX | struktur: tabel long hasil normalisasi (grid asli dipivot ke long)
- Periode observasi: 2018Q1 (nasional); 2022Q2 (kota) s.d. 2025Q3 | frekuensi: Triwulanan
- Cakupan geografis: 18 kota + agregat nasional
- Lisensi/ketentuan: sama dengan shpr_series_2026q3
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- Struktur identik dengan vintage 2026Q3; 2018Q1-2025Q3 (nasional) dan 2022Q2-2025Q3 (kota).
- Nilai tersimpan presisi penuh (bukan 2 desimal) -> perlu harmonisasi presisi sebelum digabung dengan vintage 2026Q3.
- Perbandingan antar-vintage: 1.168 dari 1.172 nilai overlap berubah, selisih maks 0,0101 titik indeks -> hanya pembulatan, tidak ada revisi metodologis.

### Data Series Survei Harga Properti Residensial di Pasar Primer Triwulan III 2026

- Institusi: Bank Indonesia | format: XLSX | struktur: tabel long hasil normalisasi (grid asli dipivot ke long)
- Periode observasi: 2019Q1 (nasional); 2022Q2 (kota) s.d. 2026Q3 | frekuensi: Triwulanan
- Cakupan geografis: 18 kota + agregat nasional
- Lisensi/ketentuan: Tidak ada lisensi data terbuka eksplisit; footer '© Bank Indonesia'; metadata SHPR §1.4: data agregat bersifat publik, sumber & data individual dirahasiakan (UU 23/1999)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- Struktur: 3 sheet (TABEL 1 indeks nasional per tipe, TABEL 2 indeks 18 kota x tipe, TABEL 3 pertumbuhan QoQ & YoY).
- TABEL 1: 2019Q1-2026Q3 (31 triwulan). TABEL 2: 2022Q2-2026Q3 (18 triwulan, 19 area termasuk 'GABUNGAN 18 KOTA'). TABEL 3: 2022Q2-2026Q3.
- Audit tabel long: 1.492 baris index, 2.736 baris pertumbuhan, 0 missing, 0 duplikat kunci.
- Konsistensi: pertumbuhan publik mereproduksi indeks (selisih maks 0,012 pp); NASIONAL vs GABUNGAN 18 KOTA selisih maks 0,005 titik indeks.
- Catatan kualitas: 46 dari 76 seri kota punya nilai identik beruntun (carry-forward); 321 baris pertumbuhan bernilai 0,00%; 44 nilai pertumbuhan di luar pagar 3xIQR (rentang -3,19% s.d. +13,84%).
- Vintage 2026Q3 membuang 2018Q1-Q4 yang ada di vintage 2025Q3 -> arsip wajib disimpan.

### SUP-001 Data Supply Perumahan

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: 2020-06 s.d. 2026-11 | frekuensi: Bulanan
- Cakupan geografis: Nasional (38 provinsi, 457 kab/kota, 2.571 kecamatan, 33.889 perumahan, 14.624 pengembang)
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- Fakta supply: 274.823 baris x 18 kolom. Level = proyek (nama perumahan) + pengembang + kecamatan/kabupaten/provinsi + tipeRumah (tapak/susun) + bulan + 10 kolom status unit.
- Total 3.390.002 unit: Terjual 2.199.106 (64,9%), Kavling 844.729, Komersil 247.320, Ready 44.105, Dibooking 43.956, Pembangunan 9.049, Tersedia 1.737.
- PERINGATAN SEMANTIK: kolom 'updatedAt: Month' adalah timestamp perubahan status, bukan periode laporan. Menjumlahkan unit antar bulan akan menghitung ulang unit yang statusnya berubah (Kavling -> Terjual). Stok harus didefinisikan ulang, mis. sum record dengan tanggal observasi <= t.
- Tidak ada kode numerik provinsi/kabupaten - hanya nama; join ke master wilayah BPS wajib dilakukan.

### SUP-001 Data Supply Perumahan

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: 2020-06 s.d. 2026-11 | frekuensi: Bulanan
- Cakupan geografis: Nasional (38 provinsi, 457 kab/kota, 2.571 kecamatan, 33.889 perumahan, 14.624 pengembang)
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-002 Data Supply Perumahan Berdasarkan Provinsi

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 38 provinsi
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- 38 provinsi x 10 kolom status unit, kumulatif s.d. 24 Agt 2026 (tanpa kolom waktu).
- Top 5: Jawa Barat 867.964, Jawa Timur 311.043, Banten 262.087, Sulawesi Selatan 238.299, Jawa Tengah 228.396 unit.

### SUP-002 Data Supply Perumahan Berdasarkan Provinsi

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 38 provinsi
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-003 Data Supply Perumahan Berdasarkan Kabupaten

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 457 kabupaten/kota
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-003 Data Supply Perumahan Berdasarkan Kabupaten

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 457 kabupaten/kota
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-004 Data Supply Perumahan Berdasarkan Asosiasi

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 22 asosiasi pengembang
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-004 Data Supply Perumahan Berdasarkan Asosiasi

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 22 asosiasi pengembang
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-005 Data Supply Perumahan Berdasarkan Pengembang

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 14.624 pengembang
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- 14.624 pengembang x 10 kolom status unit, kumulatif (tanpa kolom waktu).
- Sumber utama fitur Developer Market Insights: performa dan portofolio tiap pengembang.

### SUP-005 Data Supply Perumahan Berdasarkan Pengembang

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: Kumulatif s.d. 24 Agt 2026 | frekuensi: Kumulatif
- Cakupan geografis: 14.624 pengembang
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-006 Data Supply Perumahan Berdasarkan Perumahan

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: 2020-06 s.d. 2026-11 | frekuensi: Bulanan
- Cakupan geografis: 33.889 nama perumahan
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-006 Data Supply Perumahan Berdasarkan Perumahan

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: 2020-06 s.d. 2026-11 | frekuensi: Bulanan
- Cakupan geografis: 33.889 nama perumahan
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### SUP-007 Data Supply Perumahan Berdasarkan Tipe Rumah

- Institusi: BP Tapera | format: CSV | struktur: 
- Periode observasi: 2020-06 s.d. 2026-11 | frekuensi: Bulanan
- Cakupan geografis: Nasional, tipeRumah: tapak & susun
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- 147 baris = tipeRumah (tapak/susun) x bulan (2020-06 s.d. 2026-11). Kolom unit sama 10 status.
- Ini satu-satunya tabel supply Tapera dengan dimensi waktu yang siap untuk time series, namun hanya 2 kategori tipe dan level nasional.

### SUP-007 Data Supply Perumahan Berdasarkan Tipe Rumah

- Institusi: BP Tapera | format: XLSX | struktur: 
- Periode observasi: 2020-06 s.d. 2026-11 | frekuensi: Bulanan
- Cakupan geografis: Nasional, tipeRumah: tapak & susun
- Lisensi/ketentuan: CC-BY-4.0 (Visibilitas Publik, Akses File Mentah)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Indeks Harga Properti Perumahan 2025

- Institusi: BPS | format: PDF | struktur: 
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan (publikasi); underlying SHPP bulanan
- Cakupan geografis: 58 kabupaten/kota, 36 provinsi
- Lisensi/ketentuan: 'Hak Cipta © 2023 Badan Pusat Statistik'; tautan ketentuan penggunaan di halaman publikasi
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`
- Metode: Survei Harga Properti Perumahan (SHPP).
- Cakupan: 36 provinsi terpilih, 58 kabupaten/kota pada 2025. Responden: developer aktif; syarat proyek >20 ha atau apartemen >200 unit; 3 responden perumahan + 2 apartemen per kab/kota.
- Frekuensi: TAHUNAN. Harga dicatat pada Maret tahun berjalan vs Maret tahun sebelumnya.
- Basis indeks: Maret 2019 = 100. Indeks nasional 2020-2025: 100,02 / 102,27 / 104,23 / 106,61 / 105,52 / 107,46 (rumah 100,49/102,11/104,97/106,61/105,52/107,46; apartemen 100,02/102,27/104,23).
- Perubahan bobot: indeks 2020-2022 memakai bobot nilai agunan KPR 2018; 2023-2025 memakai bobot agunan 2022 -> seri tidak boleh disambung tanpa harmonisasi.
- Publikasi PDF TIDAK memuat tabel indeks per kabupaten/kota (hanya grafik nasional + Lampiran 1 cakupan wilayah 58 kab/kota dengan kode BPS). Data per wilayah harus diambil dari BPS Statistics Table / Web API (belum terverifikasi).
- Lampiran 2 memuat kuesioner SHPP: blok I memuat identitas properti (nama perumahan, alamat, jenis properti, nama & alamat pengembang), blok III-IV memuat luas lahan, harga tanah, harga per m2, aksesibilitas. Microdata SHPP berisi data level properti tetapi aksesnya terbatas (permintaan data mikro BPS).

### Indikator Perumahan dan Kesehatan Lingkungan 2025

- Institusi: BPS | format: PDF | struktur: 
- Periode observasi: 2023 s.d. 2025 | frekuensi: Tahunan (Susenas Maret)
- Cakupan geografis: Nasional dan provinsi
- Lisensi/ketentuan: Hak Cipta BPS; wajib mengutip BPS
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Statistik Kesejahteraan Rakyat 2025

- Institusi: BPS | format: PDF | struktur: 
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan
- Cakupan geografis: Nasional, provinsi, kabupaten/kota
- Lisensi/ketentuan: Hak Cipta BPS; wajib mengutip BPS
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Statistik Perumahan 2026 (backlog kepemilikan & backlog kelayakhunian)

- Institusi: BPS | format: PDF | struktur: 
- Periode observasi: 2025 s.d. 2026 | frekuensi: Tahunan (Susenas Maret)
- Cakupan geografis: Nasional, 38 provinsi, 514 kabupaten/kota
- Lisensi/ketentuan: Hak Cipta BPS;-commercial reproduction prohibited without written permission; wajib mengutip BPS
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### 11.1.1.(a) Persentase Rumah Tangga yang Memiliki Akses Terhadap Hunian Yang Layak Menurut Kabupaten/Kota

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 514 kabupaten/kota
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### 11.1.1.(a) Persentase Rumah Tangga yang Memiliki Akses Terhadap Hunian Yang Layak Menurut Provinsi

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 39 provinsi
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Indeks Harga Properti Perumahan (IHPP) (Maret 2019=100) Menurut Jenis Properti

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2019 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 3 jenis properti (indeks, bukan harga rupiah)
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Pertumbuhan Indeks Harga Properti Perumahan (IHPP) (Tahun ke Tahun) (Maret 2019=100) Menurut Jenis Properti

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2019 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 3 jenis properti (pertumbuhan YoY)
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Persentase Rumah Tangga yang Tinggal di Bangunan Tempat Tinggal dengan luas lantai lebih dari sama dengan 7.2 m2 per kapita menurut Kabupaten/Kota

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 514 kabupaten/kota
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### [Metode Baru] Pengeluaran per Kapita Disesuaikan

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2026 s.d. 2026 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 553 observasi lintas 579 kategori wilayah
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Persentase Rumah Tangga Yang Memiliki Akses Terhadap Layanan Sumber Air Minum Layak Dan Berkelanjutan (40% Bawah), Menurut Daerah Tempat Tinggal

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2019 s.d. 2019 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 3 daerah tempat tinggal
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Proporsi Rumah Tangga Yang Memiliki Akses Terhadap Layanan Sanitasi Layak

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 39 provinsi
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Proporsi rumah tangga dengan status kepemilikan rumah milik dan sewa/kontrak menurut provinsi

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2023 s.d. 2023 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 39 provinsi x 2 status kepemilikan
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

### Persentase Rumah Tangga menurut Provinsi dan Status Kepemilikan Bangunan Tempat Tinggal yang Ditempati Milik Sendiri

- Institusi: BPS | format: JSON (BPS Statistics Table payload) | struktur: grid sheet decoded
- Periode observasi: 2025 s.d. 2025 | frekuensi: Tahunan (halaman statistik-table hanya mengembalikan tahun terbaru)
- Cakupan geografis: 39 provinsi
- Lisensi/ketentuan: BPS Terms of Use: wajib mengutip BPS (judul, tanggal akses, tautan)
- Pratinjau data: `data/preview/` | kamus kolom: `data/audit/data_dictionary.xlsx`

## 6. Hasil audit kualitas

| Dataset | Kategori | Pemeriksaan | Severity | Detail |
|---|---|---|---|---|
| shpr_series_2025q3 | missing | missing_by_column | INFO | 141 sel kosong; kolom terparah col_1 (9 sel) |
| shpr_series_2025q3 | missing | missing_by_column | INFO | 568 sel kosong; kolom terparah col_1 (99 sel) |
| shpr_series_2025q3 | missing | missing_by_column | INFO | 932 sel kosong; kolom terparah col_1 (100 sel) |
| shpr_series_2026q3 | missing | missing_by_column | INFO | 141 sel kosong; kolom terparah col_1 (9 sel) |
| shpr_series_2026q3 | missing | missing_by_column | INFO | 655 sel kosong; kolom terparah col_1 (99 sel) |
| shpr_series_2026q3 | missing | missing_by_column | INFO | 1729 sel kosong; kolom terparah col_1 (100 sel) |
| shpr_series_2026q3 | value | negative_values | WARNING | kolom col_49 punya 8 nilai negatif |
| shpr_series_2026q3 | value | outlier_3iqr | INFO | kolom col_49: 2 nilai di luar pagar 3xIQR [-0.81, 1.08] |
| sup_001_data_supply_perumahan_csv | missing | missing_by_column | INFO | 2108 sel kosong; kolom terparah Pengembang Asosiasi - AsosiasiId → Singkatan (2108 sel) |
| sup_001_data_supply_perumahan_csv | duplicate | duplicate_on_candidate_key | WARNING | 271586 duplikat pada kunci kandidat ['Wilayah - Kode Wilayah → Provinsi', 'updatedAt: Month', 'tipeRumah'] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 53131 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 1355 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 15345 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 13937 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 21523 nilai di luar pagar 3xIQR [-12.0, 16.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Komersil: 16224 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 339 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 3822 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 315 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_001_data_supply_perumahan_csv | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 37985 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 1 nilai di luar pagar 3xIQR [-74230.0, 107017.5] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 2 nilai di luar pagar 3xIQR [-423.5, 619.5] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 2 nilai di luar pagar 3xIQR [-2128.75, 3219.25] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 2 nilai di luar pagar 3xIQR [-3651.75, 5243.5] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 1 nilai di luar pagar 3xIQR [-151511.0, 216881.5] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Komersil: 5 nilai di luar pagar 3xIQR [-7457.5, 10805.5] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 4 nilai di luar pagar 3xIQR [-51.0, 68.0] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 4 nilai di luar pagar 3xIQR [-460.75, 619.0] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 3 nilai di luar pagar 3xIQR [-64.25, 88.0] |
| sup_002_data_supply_perumahan_provinsi_csv | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 5 nilai di luar pagar 3xIQR [-8639.25, 12341.5] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 22 nilai di luar pagar 3xIQR [-5707.0, 8013.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 55 nilai di luar pagar 3xIQR [-27.0, 36.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 26 nilai di luar pagar 3xIQR [-187.0, 254.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 38 nilai di luar pagar 3xIQR [-241.0, 326.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 30 nilai di luar pagar 3xIQR [-10316.0, 14177.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Komersil: 55 nilai di luar pagar 3xIQR [-742.0, 1008.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 75 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 86 nilai di luar pagar 3xIQR [-6.0, 8.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 105 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_003_data_supply_perumahan_kabupaten_csv | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 50 nilai di luar pagar 3xIQR [-765.0, 1034.0] |
| sup_004_data_supply_perumahan_asosiasi_csv | missing | missing_by_column | INFO | 1 sel kosong; kolom terparah Pengembang Asosiasi - AsosiasiId → Nama (1 sel) |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 3 nilai di luar pagar 3xIQR [-68490.25, 94161.75] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 3 nilai di luar pagar 3xIQR [-570.5, 761.25] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 3 nilai di luar pagar 3xIQR [-2465.5, 3362.0] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 3 nilai di luar pagar 3xIQR [-3267.0, 4429.5] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 3 nilai di luar pagar 3xIQR [-126407.5, 172753.25] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Komersil: 3 nilai di luar pagar 3xIQR [-10120.5, 14069.75] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 3 nilai di luar pagar 3xIQR [-55.5, 74.0] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 3 nilai di luar pagar 3xIQR [-294.25, 395.25] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 3 nilai di luar pagar 3xIQR [-75.0, 100.0] |
| sup_004_data_supply_perumahan_asosiasi_csv | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 3 nilai di luar pagar 3xIQR [-10680.75, 14813.25] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 614 nilai di luar pagar 3xIQR [-180.0, 247.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 638 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 804 nilai di luar pagar 3xIQR [-6.0, 8.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 1780 nilai di luar pagar 3xIQR [-3.0, 4.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 852 nilai di luar pagar 3xIQR [-345.0, 474.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Komersil: 2025 nilai di luar pagar 3xIQR [-15.0, 20.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 161 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 1232 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 179 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_005_data_supply_perumah_pengembang_csv | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 1989 nilai di luar pagar 3xIQR [-15.0, 20.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 53083 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 1355 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 15323 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 13929 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 21490 nilai di luar pagar 3xIQR [-12.0, 16.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Komersil: 16221 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 339 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 3822 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 314 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_006_data_supply_perumah_perumah | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 37968 nilai di luar pagar 3xIQR [0.0, 0.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Subsidi-Kavling: 1 nilai di luar pagar 3xIQR [-28210.5, 37614.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Subsidi-Pembangunan: 9 nilai di luar pagar 3xIQR [-175.5, 234.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Subsidi-Dibooking: 14 nilai di luar pagar 3xIQR [-303.0, 404.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Subsidi-Ready: 33 nilai di luar pagar 3xIQR [-1.5, 2.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Subsidi-Terjual: 5 nilai di luar pagar 3xIQR [-38491.5, 51322.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Komersil: 2 nilai di luar pagar 3xIQR [-7195.5, 9968.5] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Komersil-Pembangunan: 19 nilai di luar pagar 3xIQR [-24.0, 32.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Komersil-Dibooking: 14 nilai di luar pagar 3xIQR [-238.5, 325.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Komersil-Tersedia: 16 nilai di luar pagar 3xIQR [-19.5, 26.0] |
| sup_007_data_supply_perumah_tipe_rumah_csv | value | outlier_3iqr | INFO | kolom Komersil-Terjual: 4 nilai di luar pagar 3xIQR [-7270.0, 10233.5] |
| shpr_index_2025Q3 | value | outlier_3iqr | INFO | kolom index_2018_100: 12 nilai di luar pagar 3xIQR [85.1425, 131.6479] |
| shpr_index_2025Q3 | time_series | repeated_values | INFO | 30 rangkaian nilai identik beruntun (indikasi carry-forward) |
| shpr_index_2026Q3 | value | outlier_3iqr | INFO | kolom index_2018_100: 16 nilai di luar pagar 3xIQR [85.17, 132.5075] |
| shpr_index_2026Q3 | time_series | repeated_values | INFO | 46 rangkaian nilai identik beruntun (indikasi carry-forward) |

## 7. Kelayakan untuk masing-masing fitur proyek

| Fitur | Kebutuhan data | Dataset | Status | Catatan |
|---|---|---|---|---|
| Market Overview | Indeks harga + pertumbuhan per wilayah/periode | SHPR/IHPR Primer (BI) + IHPP (BPS) | TERPENUHI | IHPR triwulanan 18 kota; IHPP tahunan 58 kab/kota (nasional, 3 jenis properti). Dua konstruktor berbeda -> jangan dijumlahkan |
| Regional Price Explorer | Indeks per wilayah & tipe rumah | SHPR (18 kota x 3 tipe) + IHPP (nasional x 3 jenis) | TERPENUHI sebagian | Cakupan luas untuk IHPP,IHPR hanya 18 kota; seri kota 18 triwulan |
| Price Forecasting | Time series indeks harga | SHPR (31 triwulan nasional, 18 triwulan kota) | TERPENUHI dengan catatan | Sejarah kota pendek -> model global/hierarkis, bukan per-kota |
| Housing Conditions | Backlog & indikator hunian layak | BPS Statistik Perumahan 2026 + Indikator Perumahan & Kesehatan Lingkungan 2025 + tabel statistik BPS (hunian layak) | TERPENUHI | Backlog 1 & 2 per provinsi/kab-kota (observasi 2025-2026); hunian layak per kap/kota; luas lantai >=7,2 m2 per kapita |
| Developer Market Insights | Indeks harga, supply, kondisi perumahan | BP Tapera SUP-001/002/003/005/007 + SHPR | TERPENUHI dengan catatan | Supply nyata per proyek/pengembang/status unit; bulan = timestamp perubahan status sehingga stok harus didefinisikan ulang; tanpa kode wilayah numerik |
| Affordability Context | Harga properti + ekonomi rumah tangga kompatibel | BPS pengeluaran per kapita + backlog + Tapera (unit) + SHPR (indeks) | TERPENUHI sebagian | Belum ada harga per unit; affordability index harus dinyatakan sebagai indeks relatif, bukan rasio harga/pendapatan |

## 8. Keterbatasan data

- SHPR hanya mencakup 18 kota (Jabodebek & Banten, Bandung, Surabaya, Semarang, Yogyakarta, Manado, Makassar, Denpasar, Pontianak, Banjarmasin, Bandar Lampung, Palembang, Padang, Medan, Batam, Balikpapan, Pekanbaru, Samarinda). Tidak boleh diklaim mewakili pasar properti Indonesia.
- Indeks harga bukan harga dalam rupiah; tidak boleh disajikan sebagai harga jual rumah.
- SHPR tidak memuat data supply: survei BI mengumpulkan unit terbangun/terjual tetapi tidak dipublikasikan.
- Seri indeks kota hanya 18 triwulan (2022Q2-2026Q3); seri nasional 31 triwulan (2019Q1-2026Q3), vintage lama menambah 2018Q1-Q4.
- 46 dari 76 seri kota pada vintage 2026Q3 memiliki nilai indeks identik beruntun (carry-forward).
- Perubahan tahun dasar indeks (2002=100 -> 2018=100) terjadi di 2022Q3; seri tidak boleh digabung tanpa harmonisasi.
- Tidak ada dataset harga per properti individual dari sumber resmi, sehingga fitur prediksi harga individual dan affordability index belum dapat dikerjakan.
- Outlier pada kolom unit BP Tapera (ribuan nilai di luar pagar 3xIQR) adalah artefak distribusi banyak nol pada kolom status, bukan kesalahan data. Ambang IQR tidak cocok untuk kolom count sparse; pakai aturan bisnis (unit > 0, status berurutan) saat validasi Silver.
- Kode wilayah BP Tapera berupa nama (KAB ACEH BARAT, KOTA PALEMBANG), sedangkan BPS memakai kode BPS; join wajib lewat master wilayah, dan normalisasi nama (huruf besar, prefiks KAB/KOTA) wajib.
- Ekstraksi tabel backlog dari PDF Statistik Perumahan 2026 mencapai 39/39 baris provinsi, tetapi 468 dari 514 nama kabupaten/kota unik untuk backlog 1 (483 untuk backlog 2). Sisa baris hilang karena watermark BPS memotong nilai di dalam sel; tabel hunts layak per kabupaten/kota dari BPS statistics-table (514 baris) dipakai sebagai pelengkap.

## 9. Rekomendasi dataset utama

- **Indeks harga regional (utama)**: SHPR/IHPR Primer Bank Indonesia - dipakai untuk trend, perbandingan kota, dan forecasting indeks.
- **Pendukung cakupan geografis**: IHPP BPS - ditampilkan terpisah (konstruktor berbeda).
- **Arsip**: `shpr_series_2025Q3.xlsx` untuk memulihkan 2018Q1-Q4.

## 10. Dataset tambahan yang masih dibutuhkan

- Backlog kepemilikan & kelayakan hunian, jumlah rumah tangga, kondisi rummah dan fasilitas (BPS).
- Data supply perumahan per wilayah dan tipe (BP Tapera SUP-001/002/003/007).
- Pengeluaran dan pendapatan rumah tangga untuk konteks affordability (BPS).
- Sumber harga per unit (asking price) yang legal & terlacak bila fitur prediksi harga individual mau dikerjakan.

## 11. Kesimpulan

Data **sudah cukup** untuk membangun dan mendemonstrasikan: dashboard indeks harga regional (18 kota), perbandingan antarkota dan tipe rumah, pipeline ingestion otomatis (Bronze-Silver-Gold Delta di ADLS/Spark/ADF), aplikasi web dengan API analitik (API Gold dan API Prediksi), serta model forecasting indeks harga dengan 5 siklus retraining walk-forward multi-origin (`ml/retraining_cycles.py`, artefak parquet/ORC di `data/ml/retraining_cycles/`; tidak ada model yang dipromosikan otomatis).

**Koreksi 5 Desember 2026.** Paragraf versi sebelumnya menyatakan bahwa pipeline ADF dan notebook Synapse belum pernah dieksekusi sehingga container `bronze`, `silver`, dan `gold` di ADLS masih kosong. Pernyataan itu sudah tidak berlaku. Pipeline Bronze→Silver→Gold sudah berjalan end-to-end di Azure (run `7cf2ff46` Bronze, gate checksum, dan Silver `Succeeded`; run `9e62b730` Gold `Succeeded`), dan isi ADLS sekarang: bronze 38 blob, processed 33, metadata 13, silver 160, gold 11, audit 23. Dashboard, API Gold, dan API Prediksi juga sudah live di satu Azure Functions (https://func-ihmi.azurewebsites.net/).

Data **belum cukup** untuk: fitur Housing Conditions (backlog/kelayakan), indikasi supply Developer Market Insights, affordability index, dan prediksi harga rumah individual. Fitur-fitur ini bergantung pada dataset BPS dan BP Tapera yang statusnya masih menunggu verifikasi.
