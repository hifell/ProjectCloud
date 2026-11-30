# Arsitektur Cloud - Azure (Synapse Spark + ADLS Gen2 + ADF)

Dokumen ini adalah counterpart lokal dari pipeline Medallion. Prinsipnya satu:
**ADF adalah port dari pipeline lokal, bukan tulis ulang.** Script Python yang
sama dijalankan di Synapse Spark; yang berubah hanya lokasi folder data.

---

## 1. Komponen

| Komponen | Nama | Fungsi | Akun |
|---|---|---|---|
| Resource Group | `rg-projectcloud` | Semua sumber daya | killian |
| Storage Account | `stgprojectcloud` | ADLS Gen2, HNS aktif | killian |
| Synapse Workspace | `ws-projectcloud` | Spark pool + notebook | killian |
| Spark Pool | `spark-projectcloud` | autoScale 0-2, Delta aktif | killian |
| Data Factory | `adf-projectcloud` | Orkestrasi pipeline | killian |
| Consumption App | `app-consumption` | Y1 - Consumption Functions | killian |
| Container | `bronze` | 33 file sumber mentah | ADLS |
| Container | `silver` | 18 tabel Delta | ADLS |
| Container | `gold` | 10 tabel Parquet | ADLS |
| Container | `audit` | Log, fingerprint, laporan validasi | ADLS |
| Container | `metadata` | source registry + manifest checksum | ADLS |

Kenapa 5 container, bukan 3: Bronze/Silver/Gold adalah layer Medallion (§2.3.4),
sedangkan `audit` dan `metadata` adalah artefak operasional. Pemisahan ini
membuat lifecycle policy bisa diterapkan terpisah - layer data immutable
membeku setelah 90 hari, sementara `audit`/`metadata` tetap ditulis setiap run.

> Catatan: Spark pool, bukan Databricks. Keputusan ini sudah final dan
> sudah dipakai di JSON ADF di repo ini.

### Alur data

```
Sumber resmi                Bronze (ADLS)              Silver (ADLS)          Gold (ADLS)
-----------                 --------------              -----------          -----------
BI SHPR (5 file)  ──┐
BPS publikasi (4)  ──┤
BPS tabel (10)     ──┼──▶  raw/  33 file Immutable ──▶ 18 tabel Delta ──▶ 10 tabel Parquet
BP Tapera (14)     ──┘      + checksums.csv            + mirror CSV          + validator 127 uji
                            (metadata/)
                                    ▲
                                    │  ADF trigger harian 02:00 WIB
                          Synapse Spark pool
                    (script Python yang sama dgn pipeline lokal)
```

Bronze dibaca Python (openpyxl/pandas untuk XLSX & ZIP), Silver/Gold ditulis
Spark. Karena itu Bronze perlu mount filesystem, bukan hanya `abfss://`.

---

## 2. Pemetaan path

Di lokal, semua script menghitung path dari `ROOT`:

```
<repo>/data/raw       -> data/raw
<repo>/data/silver    -> data/silver
<repo>/data/gold      -> data/gold
<repo>/data/audit     -> data/audit
<repo>/data/metadata  -> data/metadata
```

Di cloud, folder data di-mount dari ADLS dan posisi lokalnya di-override lewat
environment variable `PROJECTCLOUD_DATA_ROOT`:

```
/mnt/projectcloud/data/raw       -> abfss://bronze@stgprojectcloud.dfs.core.windows.net
/mnt/projectcloud/data/silver    -> abfss://silver@...
/mnt/projectcloud/data/gold      -> abfss://gold@...
/mnt/projectcloud/data/audit     -> abfss://audit@...
/mnt/projectcloud/data/metadata  -> abfss://metadata@...
```

Perubahan di kode hanya 3 baris per file library:

```python
# scripts/_pipeline_lib.py, scripts/_silver_lib.py, scripts/_gold_lib.py
DATA = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
```

Lokal tetap `<repo>/data` karena env var tidak di-set. Tidak ada `if cloud`
di mana pun - logika bisnis identik.

### Kenapa tidak pakai `abfss://` langsung sebagai path?

Script Python memakai `pathlib` untuk membaca file raw (XLSX, ZIP, JSON) dan
`openpyxl`/`pandas` untuk mem-parsingnya. Path `abfss://` hanya bisa dibaca
oleh Spark, bukan oleh library file biasa. Karena Bronze berisi file yang
dibaca Python (bukan hanya Spark), container harus di-mount ke filesystem
node Synapse.

Konsekuensinya: script Silver/Gold yang menulis lewat Spark langsung ke
path mount tetap aman, karena Spark menulis lewat driver node yang sama.

---

## 3. Yang berubah di kode, dan yang tidak

### Berubah

| File | Perubahan | Alasan |
|---|---|---|
| `scripts/_pipeline_lib.py` | `DATA` dari env var; `curl()` punya fallback `urllib` | Image Synapse Spark mungkin tanpa binary `curl` |
| `scripts/_silver_lib.py` | `DATA` dari env var; helper `rel()`; `spark_session()` punya cabang Synapse | Path di luar repo; session Spark sudah ada |
| `scripts/_gold_lib.py` | `DATA` dari env var; helper `rel()` | Path di luar repo |
| `scripts/run_silver_pipeline.py` | `_run_step_inprocess()` | Subproses baru tidak punya session Spark |
| `scripts/run_gold_pipeline.py` | `_run_script()` punya cabang in-process | Sama |
| `scripts/audit_shpr.py` | Ditambah fungsi `main()` | Semua langkah harus punya entry point seragam |

### Tidak berubah

Seluruh logika bisnis: parsing SHPR, mapping geografi Tapera, agregasi
supply, kontrak tabel Gold, 127 uji validator. Berkas raw tidak pernah
diubah (§2.3.4).

### Dua jebakan yang sudah ditangani

**1. Subproses = session Spark baru tanpa master.**
Spark session Synapse hanya ada di proses notebook. Kalau `run_silver_pipeline.py`
memanggil `build_silver_bi.py` lewat `subprocess`, subproses itu akan membuat
session sendiri, tidak menemukan master, dan gagal. Solusinya: jalankan
langkah in-process (`_run_step_inprocess`).

**2. `relative_to(ROOT)` melempar ValueError.**
Kalau `PROJECTCLOUD_DATA_ROOT` menunjuk ke `/mnt/...` (di luar repo),
`path.relative_to(ROOT)` gagal. Helper `rel()` mengembalikan path penuh
dalam kasus itu, path relatif kalau masih di dalam repo.

---

## 4. Notebook Synapse

Empat notebook di `synapse/notebooks/`:

| Notebook | Pipeline ADF | Isi |
|---|---|---|
| `nb_bronze_ingest.ipynb` | `PL_Bronze_Ingest` | Unduh 33 sumber -> container `bronze` |
| `nb_bronze_verify.ipynb` | `PL_Bronze_Ingest` | Gate checksum 33 file raw |
| `nb_silver_build.ipynb` | `PL_Silver_Transform` | 18 tabel Delta + `validate_silver` |
| `nb_gold_build.ipynb` | `PL_Gold_Publish` | 10 tabel Parquet + validator 127 uji |

Notebook **tidak** berisi logika bisnis - hanya mount, set env var, panggil
script. Kalau ada bug transformasi, perbaikannya di `scripts/`, bukan di
notebook. Ini yang membuat ADF tetap sinkron dengan pipeline lokal.

### Environment variable di Synapse

| Variable | Nilai | Sumber |
|---|---|---|
| `PROJECTCLOUD_DATA_ROOT` | `/mnt/projectcloud/data` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_SPARK_MODE` | `synapse` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_STORAGE_ACCOUNT` | `stgprojectcloud` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_REPO_ROOT` | (opsional) | Pipeline Spark (Configuration) |

`PROJECTCLOUD_REPO_ROOT` opsional. Kalau diisi, itu path repo di node Spark.
Kalau tidak, notebook mencari sendiri: ia menelusuri direktori kerja dan
parent-nya untuk marker `scripts/_cloud_lib.py`, dengan kandidat
`/mnt/projectcloud/repo`, `/workspace/ProjectCloud`, `/home/code/projectcloud`.

Kenapa tidak hardcode satu path: workspace Synapse yang ter-link ke GitHub
menaruh isi repo di workspace storage, dan lokasinya bergantung cara link-nya
dibuat - tidak ada path standar yang bisa diasumsikan. Kalau gagal menemukan
repo, notebook berhenti dengan pesan yang menyebut `PROJECTCLOUD_REPO_ROOT`.

Apapun hasilnya, script yang dijalankan adalah file yang sama persis dengan
yang ada di GitHub.

> Secret (BPS API key, Synapse Spark API key) **tidak** ada di repo. Semuanya
> di Key Vault, di-reference sebagai SecureString.

---

## 5. Pipeline ADF

```
PL_Master_Orchestration
  |- Run_Bronze  -> PL_Bronze_Ingest
  |                  |- nb_bronze_ingest
  |                  |- nb_bronze_verify   (gate: checksum)
  |- Run_Silver  -> PL_Silver_Transform
  |                  |- nb_silver_build     (termasuk validate_silver)
  |- Run_Gold    -> PL_Gold_Publish
                     |- nb_gold_build       (termasuk validator 127 uji)

TR_Daily_Refresh -> PL_Master_Orchestration (harian 02:00 Asia/Jakarta)
```

Struktur folder `adf/` mengikuti layout git ADF:

```
adf/
  factory.json
  publish_config.json
  pipeline/     PL_*.json
  dataset/      DS_*.json
  linkedService/LS_ADLS_Bronze.json, LS_ADLS_Silver.json, LS_ADLS_Gold.json
  trigger/      TR_*.json
```

`LS_Synapse_Spark.json` **tidak** ada di `adf/` - file itu berisi
placeholder untuk API key Spark, jadi ia diletakkan di
`docs/cloud_templates/` dan link service-nya dibuat satu kali lewat UI ADF.
Nilai key disimpan di Key Vault, bukan di Git.

---

## 6. Deployment (manual, di browser - killian's account)

Semua langkah berikut butuh login ke portal Azure sebagai killian.

### 6.1 Resource Group + Storage

1. Portal > Create a resource group > `rg-projectcloud`, region `Southeast Asia` (Jakarta) atau `East Asia`.
2. Create a storage account > `stgprojectcloud`:
   - **Hierarchical namespace: ON** (wajib untuk ADLS Gen2 + Synapse mount).
   - **Versioning: ON** (perlindungan data raw).
   - **Secure transfer required: ON** (TLS 1.2+).
   - **Public network access: Disabled** - hanya private endpoint dari Synapse.
   - **Public blob access: Disabled**.
3. Storage > Containers > buat 5: `bronze`, `silver`, `gold`, `audit`, `metadata`.

> Kenapa public blob access dimatikan: data turunan SHPR tidak boleh bisa
> diakses lewat URL blob publik. Ini bukan sekadar formalitas untuk
> data yang berasal dari synergi BI/BPS.

### 6.2 Synapse

1. Create Synapse workspace > `ws-projectcloud`, di `rg-projectcloud`.
2. Security > Networking > allow traffic dari `Azure Synapse Workspace` saja.
3. Spark pool > `spark-projectcloud`:
   - Node size: Small (DS3 v2) atau Medium.
   - **autoScale: min 0, max 2** - matikan saat tidak dipakai biar tidak burns credit.
   - Delta Lake: aktif (default di image Synapse).
4. Workspace > Git > link ke `hifell/ProjectCloud`, branch `main`.
   - **Root folder: biarkan kosong (repo root)** - jangan diisi `synapse/`.
     Kalau hanya `synapse/` yang di-sync, folder `scripts/` tidak ada di node
     Spark dan pipeline tidak punya kode yang bisa dipanggil.
   - Kalau `scripts/` ternyata tidak tersedia, isi `PROJECTCLOUD_REPO_ROOT`
     di konfigurasi Spark pool dengan path repo di node.
5. Notebook > buat 4 dari `synapse/notebooks/`.
   - Notebook Synapse dibuat lewat UI Synapse Studio, bukan Syn git sync.
     `synapse/notebooks/*.ipynb` di repo adalah sumber isinya - salin
     manual, atau pakai `az synapse spark notebook import` yang membaca
     file .ipynb yang sama.

### 6.3 ADF

1. Create Data Factory > `adf-projectcloud`.
2. Author > Git connection > `GitHub`, repo `hifell/ProjectCloud`, branch `main`,
   root folder `adf`.
3. Publish branch: `adf_publish` (see `adf/publish_config.json`).
4. Linked services (lewat UI, karena butuh credential):
   - `LS_Synapse_Spark` - Azure Synapse Spark, isi dari `docs/cloud_templates/LS_Synapse_Spark.json`.
   - `LS_ADLS_Bronze`, `LS_ADLS_Silver`, `LS_ADLS_Gold` - Azure Blob Storage,
     Managed Identity, satu per container (dari `adf/linkedService/`).

### 6.4 Akses dan biaya

| Anggota | Peran | Alasan |
|---|---|---|
| killian | Owner | Manage semua sumber daya |
| anggota 2 | Storage Blob Data Contributor | Contributor saja **tidak** cukup untuk menulis ke ADLS dari Synapse |
| anggota 3 | Storage Blob Data Contributor | Sama |

Alasan peran khusus: untuk Spark/Synapse menulis Delta dan Parquet ke ADLS,
`Storage Blob Data Contributor` diperlukan di luar `Contributor` biasa.
Pemberian `Storage Blob Data Contributor` **hanya** di 5 container di atas,
bukan di seluruh subscription.

Budget alert di subscription: 80% dari budget bulanan, dimatikan auto-shutdown
cluster kalau lewat.

---

## 7. Consumption API (Y1)

`scripts/gold_api.py` sudah dipisah supaya intinya bisa dipakai ulang tanpa
mengubah frontend:

```python
route(method, path, params) -> (status_code, payload_dict)
```

Di lokal, `route()` dipakai HTTP server stdlib (`--serve --port 8080`).
Di cloud, tiap rute jadi satu Azure Function yang memanggil `route()` yang
sama. Frontend tidak berubah - yang berubah hanya transport.

Karena `gold_api.py` membaca Gold lewat `_gold_lib.PARQUET`, env var
`PROJECTCLOUD_DATA_ROOT` otomatis berlaku di Functions (Functions App
memakai mount yang sama dengan Synapse).

---

## 8. Reproduksi lokal vs cloud

| Aspek | Lokal | Cloud |
|---|---|---|
| Pemicu | `python3 scripts/run_silver_pipeline.py` | ADF trigger harian 02:00 |
| Penyimpanan | `<repo>/data` | ADLS Gen2 5 container |
| Spark | `local[2]`, JDK 17 + jar Delta di `libs/` | Spark pool Synapse |
| Kode | identik | identik |
| Output Silver | 18 tabel Delta | 18 tabel Delta, byte berbeda ( Delta versioning internal) |
| Output Gold | 10 tabel Parquet | 10 tabel Parquet, isi identik |

Yang **tidak** identik: byte Delta. Delta menyimpan state internal (_delta_log)
yang berbeda antar write, jadi perbandingan byte Silver lokal vs cloud tidak
valid. Yang valid: skema, jumlah baris, dan isi tabel Gold.

> Catatan: Silver lokal memakai JDK 17 + jar Delta dari `libs/`. Di cloud
> image Synapse sudah membawa Delta, jadi `spark_session()` melewati
> konfigurasi master/jars lokal (§3).

---

## 9. Yang belum dilakukan

- Deployment nyata ke akun killian belum dijalankan. Semua JSON dan notebook
  di repo ini sudah siap, tapi belum pernah dieksekusi di Azure - jadi
  statusnya "template terverifikasi secara struktur", bukan "terverifikasi
  berjalan".
- Secrets management (Key Vault, managed identity untuk ADF ke ADLS) belum
  dikonfigurasi.
- 4 keputusan Gold yang menunggu tanda tangan manusia (D1-f, D2, D3/D3-g, D4)
  belum ditutup - lihat `docs/gold_human_decision_review.md`. Ini blocker
  sebelum Gold dipublikasikan ke Consumption API.
