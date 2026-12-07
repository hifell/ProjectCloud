# Naskah Tempel untuk `01_Laporan Akhir (1).pdf`

Dokumen ini adalah naskah siap-salin untuk PDF yang sudah dikumpulkan
(Google Docs export). Isinya tiga bagian:

1. **Bagian A** - Bab II item 9, 10, 11 yang belum ada di PDF.
2. **Bagian B** - Bab V dan Lampiran yang masih kosong di PDF.
3. **Bagian C** - Daftar koreksi angka yang sudah basi di PDF.

Semua angka di bawah sudah diverifikasi terhadap artefak repo pada
6 Desember 2026 (`data/audit/gold/gold_validation.json`,
`data/gold/parquet/*.parquet`, `scripts/gold_api.py`,
`prediction_api/app.py`, `.github/workflows/`).

---

## A.1 Peta Kesenjangan PDF terhadap RPS

Brief `FinalProject_2026ganjil_Background-Theory_A_6.pdf` mewajibkan Bab II
memuat sebelas sub-bagian bernomor. PDF saat ini hanya punya enam sub-bagian
top-level (2.1 sampai 2.6). Yang hilang adalah item 9, 10, dan 11.

| Item RPS | Status di PDF | Tindakan |
|---|---|---|
| 1 Pasar Perumahan dan Indikator Pasar Perumahan | Ada (2.1) | Tidak diubah |
| 2 Integrasi Data dan Data Engineering | Ada (2.2) | Tidak diubah |
| 3 Data Lakehouse Architecture | Ada (2.3) | Tidak diubah |
| 4 Teknologi Pengolahan dan Penyajian Data | Ada (2.4) | Tidak diubah |
| 5 Evaluasi Kualitas Data dan Sistem | Ada (2.5) | Tidak diubah |
| 6 Keamanan dan Tata Kelola Data | Ada sebagai 2.5.2.1 | Judul dan isi sudah cocok, tidak diubah |
| 7 CI/CD dan Otomatisasi Pipeline | Ada sebagai 2.5.2.2 | Judul dan isi sudah cocok, tidak diubah |
| 8 Optimasi Biaya dan Sumber Daya Cloud | Ada sebagai 2.5.2.3 | Judul dan isi sudah cocok, tidak diubah |
| 9 Sintesis Tinjauan Pustaka dan Keterkaitannya dengan RQ | **Hilang** | Tambah sebagai 2.7 |
| 10 Kedalaman Sintesis | **Hilang** | Tambah sebagai 2.8 |
| 11 Keterkaitan dengan Gap dan Research Question | **Hilang** | Tambah sebagai 2.9 |

Penomoran di bawah mengikuti penomoran PDF yang ada, bukan penomoran md.
Sub-bagian 2.6 (Penelitian Terdahulu dan Paper Acuan) tidak ada di RPS,
tetapi tetap dipertahankan karena isinya relevan dan sudah jadi rujukan
bab metodologi.

---

## A.2 Naskah Bab II 2.7 - 2.9

Tempel setelah sub-bagian 2.6.5 (Hyndman & Athanasopoulos) dan sebelum
heading `BAB III METODOLOGI`.

### 2.7. Sintesis Tinjauan Pustaka dan Keterkaitannya dengan Research Question

Tinjauan pustaka pada Bab II ini menyusun satu rantai argumentasi, bukan
kumpulan ringkasan sumber. Indikator pasar perumahan yang berasal dari tiga
lembaga punya definisi, satuan, dan cakupan yang berbeda satu sama lain,
sehingga integrasi data menuntut penyesuaian struktur, periode, dan wilayah
sebelum tabelnya dapat dibaca berdampingan. Arsitektur lakehouse menyediakan
tempat penyesuaian itu: lapisan Bronze menyimpan data mentah, Silver
menyimpan data yang sudah dibersihkan dan distandardisasi, dan Gold menyimpan
data siap analisis. Setiap transformasi punya jejak di lapisan tersebut,
sehingga setiap angka analitik dapat ditelusuri kembali ke berkas sumber
aslinya.

Hasil sintesis tersebut kemudian dipakai untuk menjawab tiga pertanyaan
penelitian. Untuk RQ1, landasan teorinya adalah integrasi data multi-sumber,
praktik data engineering, pipeline, ETL/ELT, kualitas data, arsitektur
lakehouse, medallion architecture, Delta Lake, dan Parquet. Untuk RQ2,
landasan teorinya adalah literatur pasar perumahan beserta IHPR, pertumbuhan
indeks, housing backlog, kondisi perumahan, informasi proyek, data sosial
ekonomi, dan analisis deskriptif. Untuk RQ3, landasan teorinya adalah API,
dashboard, visualisasi data, evaluasi sistem, tata kelola data, CI/CD, dan
optimasi biaya cloud.

| Research Question | Landasan teori yang mendukung | Penerapan dalam proyek |
|---|---|---|
| RQ1 - Data Engineering dan pengelolaan data | Integrasi data multi-sumber, Data Engineering, Data Pipeline, ETL/ELT, Data Quality, Data Lakehouse, Medallion Architecture, Delta Lake, Parquet | Pembangunan pipeline Bronze, Silver, dan Gold beserta validasi kualitas, tata kelola data, dan otomatisasi CI/CD |
| RQ2 - Analisis indikator pasar perumahan | Pasar perumahan, IHPR, pertumbuhan indeks, housing backlog, kondisi perumahan, informasi proyek, data sosial ekonomi, analisis deskriptif | Analisis tren indeks, perbandingan wilayah dan tipe rumah, penyajian indikator pendukung, serta optimasi biaya komputasi |
| RQ3 - Integrasi dan penyajian informasi analitik | API, dashboard, visualisasi data, evaluasi sistem | Penyediaan data Gold melalui API read-only dan penyajian informasi dalam dashboard interaktif dengan fallback snapshot |

### 2.8. Kedalaman Sintesis

Tinjauan pustaka pada bab ini menyusun satu argumen, bukan daftar ringkasan
sumber. Argumen itu bergerak dari definisi indikator, ke cara mengolah dan
menggabungkannya, lalu ke cara menguji hasilnya.

Tahap pertama, tiap indikator pasar punya definisi, satuan, dan cakupan yang
berbeda. Integrasi data karena itu menuntut penyesuaian struktur, periode, dan
wilayah lebih dulu. Tahap kedua, arsitektur lakehouse menyediakan tempat
penyesuaian itu. Lapisan Bronze, Silver, dan Gold memisahkan data mentah dari
data yang sudah terolah, dan setiap transformasi punya jejak di lapisan itu.
Tahap ketiga, data Gold diuji lewat validasi, reproducibility, dan
idempotency. Pengujian itu menjawab dua pertanyaan: apakah keluaran pipeline
memenuhi aturan yang ditetapkan, dan apakah pipeline itu bisa dijalankan ulang
dengan hasil yang sama.

Argumen tersebut menentukan urutan implementasi pada proyek. Akuisisi dan
pembersihan mendahului standardisasi wilayah dan periode. Standardisasi
mendahului pembentukan tabel Gold. Tabel Gold mendahului penyajian lewat API
dan dashboard. Lapisan operasional menutup rangkaian itu: tata kelola data
menentukan siapa yang boleh mengakses data dan bagaimana asal-usulnya
ditelusuri, CI/CD memastikan perubahan kode maupun data tidak pernah lolos
tanpa pengujian, dan optimasi biaya menentukan apakah arsitektur yang sama
masih layak dijalankan dalam batas anggaran langganan. Ketiganya selalu
menjadi bagian dari keputusan proyek, bukan sekadar pelengkap teknis.

### 2.9. Keterkaitan dengan Gap dan Research Question

Tiga kesenjangan pada Bab I punya landasan teori yang sama-sama dibahas di
bab ini. Keterkaitan itu dirangkum berikut.

| Kesenjangan pada Bab I | Landasan teori pada Bab II | Research Question yang menjawab |
|---|---|---|
| Integrasi informasi pasar perumahan dari sumber yang berbeda | 2.1.1 Pasar Perumahan, 2.1.2 IHPR, 2.1.3 Housing Backlog, 2.1.4 Kondisi Perumahan, 2.1.5 Informasi Proyek Perumahan, 2.1.6 Data Sosial Ekonomi, 2.2.1 Integrasi Data Multi-Sumber | RQ1 dan RQ2 |
| Pengelolaan dan standardisasi data yang konsisten dan bisa ditelusuri | 2.2.2 Data Engineering, 2.2.3 Data Pipeline, 2.2.4 ETL dan ELT, 2.2.5 Data Quality, 2.2.6 Data Cleaning dan Standardisasi, 2.3.1 sampai 2.3.5 Data Lakehouse Architecture, 2.4.1 sampai 2.4.3 teknologi pengolahan | RQ1 |
| Penyajian informasi analitik yang terintegrasi | 2.4.4 Analisis Deskriptif dan Deret Waktu, 2.4.5 API, 2.4.6 Dashboard, 2.5.1 Validasi Data, 2.5.2 Reproducibility dan Idempotency, 2.5.2.1 Keamanan dan Tata Kelola Data, 2.5.2.2 CI/CD dan Otomatisasi Pipeline, 2.5.2.3 Optimasi Biaya dan Sumber Daya Cloud | RQ2 dan RQ3 |

Tiap baris menunjukkan arah yang sama. Konsep di bab kedua dipakai untuk
menjelaskan kenapa gap di bab pertama muncul. Konsep itu juga jadi dasar
penerapan pada bab metodologi dan hasil.

---

## B.1 Naskah Bab V

PDF saat ini memuat heading `BAB V KESIMPULAN DAN SARAN` dengan sub-bagian
5.1.1, 5.1.2, 5.1.3, 5.2.1, dan 5.2.2 yang masih berisi placeholder
("Nd", "Cmd", "msw"). Tempel teks berikut menggantikan placeholder tersebut.

Perhatikan juga baris `5. Hasil pembahasan` yang ada di PDF. Baris itu
tidak ada dalam RPS dan tidak punya isi. Dua pilihan: hapus baris itu
serta sub-bab 5.1.1/5.1.2/5.1.3-nya, atau isi dengan ringkasan hasil
singkat. Yang kedua lebih aman untuk penilian, jadi isian yang disarankan
disertakan di akhir bagian ini.

### 5.1. Kesimpulan

#### 5.1.1. RQ1 - Data Engineering dan Pengelolaan Data

RQ1 terjawab dengan pipeline lakehouse yang berjalan penuh di Azure. Tiga
sumber data resmi (Bank Indonesia, BPS, dan BP Tapera) ditarik ke lapisan
Bronze sebagai berkas mentah, dikonsolidasikan ke Silver sebagai 18 tabel
Delta dengan standardisasi nama, tipe, dan satuan, lalu diturunkan ke Gold
sebagai 10 tabel Parquet yang siap pakai: 49.394 baris untuk indeks harga,
pertumbuhan, backlog, kondisi hunian, sosioekonomi, supply proyek, dan dimensi
pendukung. Pipeline lengkap sudah dieksekusi end-to-end di Azure Data Factory
pada 5 Desember 2026, dan seluruh lapisan Gold di ADLS Gen2 diperbarui pada
6 Desember 2026 setelah perbaikan pemetaan geografi.

Kualitas data dijaga oleh validasi otomatis, bukan pemeriksaan manual saja.
Validator Gold menjalankan 132 aturan pada build terakhir dengan hasil
132 PASS, 0 WARNING, dan 0 FAIL; keempat keputusan tata kelola (D1-f, D2,
D3/D3-g, D4) sudah ditandatangani manusia pada 7 Desember 2026, sehingga
tidak ada lagi warning yang tersisa. Setiap tabel Silver dan Gold memiliki
sidik jari SHA-256 per berkas sehingga build ulang bisa dibandingkan, dan uji
regresi menjaga agar transformasi tidak mengubah hasil secara diam-diam. Temuan
audit penting juga tertangani di akarnya: 461 proyek Kepulauan Riau tercatat
memakai `province_code` Riau, dan setelah pemetaan Tapera diperbaiki serta Gold
mengambil kode provinsi dari `dim_geo` berdasarkan pemetaan resmi BPS, dua
aturan validator baru (`T-SPL-19` dan `T-SPL-20`) menjaga nilai itu tetap
benar.

#### 5.1.2. RQ2 - Analisis Indikator Pasar Perumahan

RQ2 terjawab lewat tabel Gold yang menormalisasi indikator dari tiga sumber
menjadi basis perbandingan yang sama. Indeks harga properti residensial Bank
Indonesia tersedia untuk 17 kota dari 2022Q3 sampai 2026Q3 dalam skala indeks
2018 = 100, sehingga tren, pertumbuhan kuartalan, dan pertumbuhan tahunan
bisa dibandingkan antarwaktu maupun antarkota. Backlog, kondisi hunian, dan
data sosioekonomi dilengkapi untuk 38 provinsi. Dari data ini terlihat pola
yang jelas: kota di luar Jawa, seperti Pontianak, Pekanbaru, dan Medan,
mencatat kenaikan indeks lebih tinggi dibanding Surabaya, sementara wilayah
dengan pendapatan tinggi relatif lebih banyak warga yang menghadap masalah
kedua, yaitu kelayakan huni dan sanitasi, bukan kepemilikan rumah. Cakupan
supply juga terlihat lengkap: 34.470 proyek perumahan Tapera dengan penanda
status terbaru dan event terbaru dipisahkan, agar data lama tidak salah dibaca
sebagai data mutakhir.

#### 5.1.3. RQ3 - Integrasi dan Penyajian Informasi Analitik

RQ3 terjawab dengan penyajian yang benar-benar hidup di cloud. Dashboard
publik, Gold API, dan Prediction API dilayani satu Azure Function App
(`func-ihmi`) pada satu origin, sehingga tidak ada masalah lintas domain dan
badge "Data & AI Live" di tampilan dapat dipercaya. Dashboard menyediakan
empat tab - ringkasan, harga dan perkiraan, kondisi daerah, serta pencarian
perumahan - untuk 38 provinsi dan 514 kabupaten/kota, dan seluruh grafik
sumbernya diambil dari API Gold, bukan angka yang ditulis manual.

Lapisan prediksi memakai model Ridge untuk horizon satu, dua, dan empat
kuartalan, dipilih lewat expanding-window cross validation dengan data
pelatihan saja, lalu dievaluasi pada 116 sampai 126 titik uji per horizon.
Pada horizon dua dan empat, model lebih baik daripada baseline naive
(MAE 0,741 berbanding 0,773, dan 0,983 berbanding 1,306); pada horizon satu,
model lebih baik pada metrik RMSE tetapi belum pada MAE. Retraining berjalan
sebagai lima siklus walk-forward yang diaudit ulang, tanpa auto-promosi:
kandidat hanya dianggap layak bila kinerjanya lebih baik dari naive, dan
pergantian champion tetap menunggu persetujuan manusia. Setiap respons
prediksi menyertakan provenance - `forecast_period`, `source_period`, dan
penanda data yang sudah usang - sehingga angka yang ditampilkan selalu bisa
ditelusuri ke periode asalnya.

### 5.2. Limitasi dan Saran Pengembangan

#### 5.2.1. Limitasi

1. **Cakupan harga tidak simetris.** Indeks harga hanya mencakup 17 kota BI,
   sedangkan backlog, kondisi, dan supply mencakup 38 provinsi. Analisis harga
   belum bisa diperluas tanpa sumber baru.
2. **Kontrak inti Gold sudah dibekukan, tetapi beberapa butir turunannya masih
   terbuka.** D-14 (cakupan `gold_supply_project_event`) tetap PROPOSED dan
   evaluasi SUP-002/SUP-003 tetap OPEN, jadi belum semua keputusan tata kelola
   di proyek ini yang tertutup.
3. **Model belum optimal pada horizon satu.** MAE h=1 (0,497) masih di atas
   naive (0,465); unggul baru pada RMSE.
4. **Pipeline ADF tidak bisa dipicu dari CLI pada subscription ini.** Run harus
   dijalankan manual dari ADF portal, dan trigger harian tetap `Stopped` demi
   menekan biaya runtime Spark.
5. **Baseline regresi Silver masih usang** pasca-remediasi geografi, sehingga
   satu dari 17 uji regresi masih gagal. Penyebabnya baseline lama, bukan data
   yang salah.
6. **Tabel event Tapera besar** (sekitar 1,1 juta baris event) dan maknanya
   "event", bukan "stok", sehingga penjumlahan langsung akan menghasilkan
   angka yang salah. Gold sudah memisahkan event dari state terbaru.
7. **Cloud dibatasi satu akun** dengan pagu biaya subscription, jadi jadwal
   otomatis, retraining terjadwal, dan feature store bersama belum diaktifkan.

#### 5.2.2. Saran Pengembangan

1. **Tutup butir tata kelola yang masih terbuka** (D-14 dan SUP-002/SUP-003),
   supaya keputusan kontrak proyek ini benar-benar habis dan tidak ada lagi
   butir yang menggantung.
2. **Automasi run ADF** lewat jalur portal atau API yang memang bekerja di
   tenant ini, dan aktifkan jadwal harian setelah biaya disetujui. Langkah
   penghasil CSV `processed` (workbook BPS dan backlog SP2026) sebaiknya ikut
   otomatis, bukan diunggah manual.
3. **Perluas cakupan model** di luar 17 kota BI dan uji model per kelompok
   wilayah, karena pola kenaikan di luar Jawa berbeda dari Jawa.
4. **Jadwalkan retraining terhadap vintage BI baru** (2026Q4 dan seterusnya)
   dengan ambang evaluasi yang tetap dan persetujuan manual sebelum promosi
   model.
5. **Perbarui baseline regresi** dan tambahkan pemantauan drift berkala dengan
   ambang yang jelas, supaya regresi data terdeteksi sebelum masuk dashboard.
6. **Kelola biaya sebagai fitur**: auto-pause Spark pool, alert anggaran
   Azure, dan feature store bersama yang dipakai lintas anggota tim.

#### 5. Hasil Pembahasan (isi opsional, jika baris ini dipertahankan)

Bab IV sudah menyajikan hasil dan analisis per tahap, termasuk penyajian
hasil, penjelasan RQ yang terjawab, dan insight kuantitatif. Ringkasnya:
348.117 baris Silver pada 18 tabel Delta turun menjadi 49.394 baris pada 10
tabel Gold; validator berjalan 132 aturan dengan 132 PASS, 0 WARNING, dan
0 FAIL; idempotensi terbukti lewat tiga run berurutan yang menghasilkan konten
identik; dashboard beserta kedua API sudah live di Azure Functions; dan model
champion dipilih lewat expanding-window cross validation tanpa kebocoran data
uji.

---

## B.2 Naskah Lampiran

PDF memuat heading `LAMPIRAN` pada halaman terakhir, dan halaman itu kosong
meskipun daftar isi menunjuk ke halaman 82 sementara PDF hanya punya 81
halaman. Tempel isi berikut di bawah heading `LAMPIRAN`.

Perbaiki juga daftar isi: hapus penunjuk halaman 82 atau tambahkan isi
sehingga panjang PDF bertambah sesuai isi yang ditambahkan.

### Lampiran A. Daftar Tabel Gold

| Tabel Gold | Isi | Baris |
|---|---|---|
| `gold_price_index` | Indeks harga properti residensial per kota dan tipe rumah | 2.680 |
| `gold_price_growth` | Pertumbuhan indeks kuartalan dan tahunan | 4.864 |
| `gold_housing_backlog` | Backlog kepemilikan rumah dan backlog perbaikan bangunan | 2.212 |
| `gold_housing_condition` | Kondisi hunian dan kelayakan bangunan | 1.148 |
| `gold_socioeconomic` | Data sosial ekonomi sebagai konteks wilayah | 623 |
| `gold_supply_project_latest` | Proyek Tapera terbaru beserta status terkini | 34.470 |
| `gold_geography_exceptions` | Kasus geografi yang perlu perhatian manual | 13 |
| `dim_geo` | Peta wilayah resmi BPS beserta kode provinsi | 3.235 |
| `dim_period` | Periode waktu baku (tahun dan kuartal) | 117 |
| `dim_wilayah_successor` | Pergantian nama wilayah antar periode | 32 |

Total 49.394 baris pada 10 tabel. Jumlah baris `gold_housing_backlog`
sebesar 2.212 memuat 36 baris dengan nilai backlog kosong yang tersebar pada
21 wilayah. Baris kosong itu dipertahankan apa adanya dan tidak diisi dengan
nilai perkiraan, sesuai kebijakan non-imputasi.

### Lampiran B. Artefak Teknis

| Artefak | Lokasi | Isi |
|---|---|---|
| Pipeline Silver | `scripts/run_silver_pipeline.py` | Build Silver dari Bronze |
| Pipeline Gold | `scripts/run_gold_pipeline.py` | Build Gold dan validasi |
| Validator Gold | `scripts/validate_gold.py` | 132 aturan kualitas |
| API Gold | `scripts/gold_api.py` | 13 rute data read-only |
| API Prediksi | `prediction_api/` | Health, prediksi, monitoring, siklus retraining |
| Dashboard publik | `frontend-public/` | Empat tab, dibangun dengan Vite |
| Deploy web | `scripts/deploy_function_app.py` | Paket dan zipdeploy ke Kudu |
| Bukti cloud | `data/audit/cloud/azure_evidence_20261206.json` | Isi ADLS, konfigurasi, bukti run |
| Dokumen arsitektur | `docs/cloud_architecture.md` | Arsitektur dan jebakan deploy |
| Checklist demo | `scripts/demo_rehearsal.py` | 28 pemeriksaan endpoint live |

### Lampiran C. Cara Menjalankan Ulang Validasi

```bash
python3 scripts/run_gold_pipeline.py --stages gold validate --force
python3 scripts/demo_rehearsal.py --base https://func-ihmi.azurewebsites.net
pytest -q
```

---

## C.1 Daftar Koreksi Angka di PDF

Angka-angka berikut masih memakai data build lama. Semuanya sudah
diverifikasi ulang terhadap artefak repo per 7 Desember 2026.

| Perbaiki | Menjadi | Alasan |
|---|---|---|
| 128 aturan validasi kontrak (muncul 4 kali) | 132 aturan | Validator sekarang punya 132 aturan setelah penambahan `T-SPL-19`, `T-SPL-20`, `T-GEO-D1f-keybasis`, dan `T-GEO-D1f-district_covered` |
| 128 pengujian | 132 pengujian | Sama |
| 124 PASS | 132 PASS | `gold_validation.json` terbaru: 132 total, 132 PASS, 0 WARNING, 0 FAIL |
| status 124 PASS / 4 WARNING / 0 FAIL (muncul 2 kali) | 132 PASS / 0 WARNING / 0 FAIL | Sama; keempat keputusan tata kelola (D1-f, D2, D3/D3-g, D4) sudah ditandatangani manusia pada 7 Desember 2026 |
| pada 1 Desember 2026 | pada 7 Desember 2026 | Build Gold terakhir tanggal 7 Desember 2026 |
| 4 endpoint terverifikasi (GET /health, POST /forecast/predict, GET /forecast/model-info, GET /forecast/monitoring) | 5 endpoint, tambahkan GET /forecast/retraining-cycles | `prediction_api/app.py` baris 61-78 punya lima endpoint |
| lima modul antarmuka (Overview, Market, Policy, Supply, Predict) - muncul 3 kali | Varian yang disajikan di cloud (`frontend-public/`) punya empat tab: Ringkasan, Harga & Perkiraan, Kondisi Daerah, Cari Perumahan. Varian pengembangan `frontend/` tetap punya lima modul | Yang live di Azure adalah `frontend-public/`; lihat `scripts/deploy_function_app.py` baris 132 |
| 45 dari 45 pengujian otomatis (termasuk 18/18 uji integrasi Prediction API dan 5/5 uji adaptor Azure Functions) | 69 dari 69 pengujian otomatis untuk seluruh repo, dengan 23 di antaranya untuk Prediction API dan adaptor Azure Functions (18 uji integrasi + 5 uji adaptor) | Suite pytest sekarang 69 passed; jalur Prediction API 23 passed |
| 13 kelompok pengecualian wilayah | 13 baris pengecualian wilayah | `gold_geography_exceptions` berisi 13 baris dengan 7 jenis pengecualian; sebutan "kelompok" tidak tepat |
| "Empat keputusan governance masih provisional" / "menunggu tanda tangan manusia" (beberapa kemunculan) | Keputusan tata kelola D1-f, D2, D3/D3-g, dan D4 sudah disetujui manusia pada 7 Desember 2026 | Status keputusan di `docs/gold_decision_freeze.md` dan `docs/gold_open_decisions.md`; kolom `decision_status` pada tabel Gold kini `approved_contract_*` |

Satu koreksi tambahan di bagian 4.4.3.1:

Kalimat berikut masih ada di PDF:

> `[PERLU DILENGKAPI: Tambahkan status uji integrasi End-to-End langsung antara frontend dashboard dan Azure Functions setelah deployment cloud selesai.]`

Deployment cloud **sudah selesai**, dan klaim di dalam kurung siku harus
dihapus. Ganti dengan kalimat:

> Uji integrasi End-to-End langsung antara frontend dashboard dan Azure
> Functions sudah dijalankan pada 6 Desember 2026 melalui checklist
> `scripts/demo_rehearsal.py`, dengan 28 pemeriksaan endpoint live seluruhnya
> PASS.

---

## C.2 Urutan Kerja yang Disarankan

1. Paste Bagian A (Bab II 2.7 sampai 2.9) sebelum heading `BAB III`.
2. Ganti placeholder Bab V dengan Bagian B.1, lalu isi baris `5. Hasil
   pembahasan` dengan ringkasan singkat di akhir B.1.
3. Isi `LAMPIRAN` dengan Bagian B.2, lalu perbarui penunjuk halaman di daftar
   isi.
4. Kerjakan koreksi Bagian C.1 dengan Find & Replace di Google Docs.
5. Perbarui daftar isi: tambah 2.7, 2.8, 2.9 pada Bab II, dan perbarui
   nomor halaman Bab V serta Lampiran.
6. Ekspor ulang PDF, lalu cek jumlah halaman dan isi halaman terakhir.

Setelah selesai, commit `Laporan Akhir.md` (yang sudah diselaraskan) dan
naskah ini ke branch utama.
