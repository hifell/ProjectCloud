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
| Spark Pool | `sparkpc` | autoScale 0-2, Delta aktif | killian |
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
> di Key Vault. Di ADF, linked service mereferensikan secret Key Vault
> (tipe `AzureKeyVault`), jadi nilai secret-nya tidak pernah muncul di file
> repo maupun di Git - ADF yang membacanya saat runtime.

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
  linkedService/LS_ADLS_Bronze.json, LS_ADLS_Silver.json, LS_ADLS_Gold.json,
                  LS_Synapse_Workspace.json
  trigger/      TR_*.json
```

`LS_Synapse_Workspace` bertipe `AzureSynapseArtifacts` dengan autentikasi
`MSI`, jadi tidak ada secret sama sekali dan aman ikut Git-sync dari
folder `adf/`.

Linked service `LS_ADLS_*` juga Managed Identity, tanpa secret.

### 6.2.1 Bentuk activity Synapse Notebook di ADF

ADF Studio menulis activity Synapse Notebook dengan `referenceName` dibungkus
`{"value": ..., "type": "Expression"}`. Bentuk ini wajib: kalau `referenceName`
ditulis sebagai string polos, ARM saat publish mencoba memvalidasinya sebagai
artifact milik factory dan gagal dengan `invalid reference '<nama>'`.
Template di `adf/pipeline/` sudah mengikuti bentuk resmi tersebut.

Tiga bentuk yang berbeda dipakai di file `adf/`, dan ketiganya punya alasan:

| Bagian | Bentuk | Kenapa |
|---|---|---|
| `notebook.referenceName` | `{"value": ..., "type": "Expression"}` | ARM memvalidasi string polos sebagai artifact factory, hasilnya `invalid reference '<nama>'` |
| `sparkPool.referenceName` | `{"value": ..., "type": "Expression"}` | sama |
| `pipeline.referenceName` (ExecutePipeline) | string polos | ARM menolak pipeline yang belum ada saat publish; string polos yang validasi ke pipeline yang benar-benar ada |
| `triggers[].pipelineReference.referenceName` | string polos | string polos diterima; bentuk `typeProperties.pipeline` justru dianggap tidak ada ("Missing or invalid pipeline references") |

`type` activity juga harus nama pendek. `Microsoft.DataFactory/factories/activities/SynapseNotebook`
diterima ARM saat publish tapi ditolak runtime dengan
`Activity '<nama>' has unrecognized activity type`. Yang benar: `SynapseNotebook`.

### 6.2.2 Trigger harus di-start eksplisit

`PUT` trigger lewat ARM hanya membuat definisi. Field `runtimeState` tetap
`Stopped` dan pipeline tidak pernah terpicu. Dua hal yang dibutuhkan:

1. Pipeline reference ditulis sebagai array `pipelines` di level `properties`,
   bukan `typeProperties.pipeline`:

   ```json
   "pipelines": [
     {"pipelineReference": {"referenceName": "PL_Master_Orchestration",
                            "type": "PipelineReference"},
      "parameters": {}}
   ]
   ```

2. Operasi `start` dijalankan setelah deploy:

   ```
   POST {factory}/triggers/{name}/start?api-version=2018-06-01
   ```

`scripts/provision_cloud.py` sudah melakukan keduanya di `deploy_adf_artifacts()`.


---

## 6. Deployment (manual, di browser - killian's account)

Semua langkah berikut butuh login ke portal Azure sebagai killian.

**Region: `France Central` untuk semua resource.** Alasannya bukan
preferensi latency, tapi batasan subscription. Azure Policy
`sys.regionrestriction` ("Allowed resource deployment regions") di subscription
Killian punya `listOfAllowedLocations` = `italynorth`, `germanywestcentral`,
`switzerlandnorth`, `norwayeast`, `francecentral`. `eastasia` dan
`indonesiacentral` **tidak** diizinkan - resource di sana ditolak policy.
Kelima region yang diizinkan semuanya support Synapse workspace, spark pool,
storage account, dan Data Factory (dicek lewat `az provider show`), jadi tidak
perlu request ke Azure support.

`France Central` dipilih dari lima itu: terdekat dengan lokasi tim
(Aix-Marseille), jadi akses portal dan debugging notebook paling cepat.

Semua resource harus satu region. Kalau Synapse dan storage beda region, setiap
commit Delta melewati WAN: Spark menulis ke storage di region lain.

Resource yang dibuat (nama final, bukan placeholder):

| Jenis | Nama | Region |
|---|---|---|
| Resource group | `rg-projectcloud` | France Central |
| Storage account | `stgprojectcloud` | France Central |
| Blob container | `bronze`, `silver`, `gold`, `audit`, `metadata` | - |
| Key vault | `kv-projectcloud` | France Central |
| Synapse workspace | `ws-projectcloud` | France Central |
| Spark pool | `sparkpc` | France Central |
| Data factory | `adf-projectcloud` | France Central |

### 6.1 Resource Group + Storage + Key Vault

1. Portal > Create a resource group > `rg-projectcloud`, region `France Central`.
2. Create a storage account > `stgprojectcloud`:
   - **Hierarchical namespace: ON** (wajib untuk ADLS Gen2 + Synapse mount).
   - **Versioning: ON** (perlindungan data raw).
   - **Secure transfer required: ON** (TLS 1.2+).
   - **Public network access: Enabled** - private endpoint bikin verifikasi
     lewat `az` mustahil dan biaya naik. Yang dilindungi tetap sama:
     **Public blob access: Disabled**, jadi tidak ada blob yang bisa diambil
     dengan URL anonim.
   - Redundancy: LRS.
3. Storage > Containers > buat 5: `bronze`, `silver`, `gold`, `audit`, `metadata`.
4. Create key vault > `kv-projectcloud`, **RBAC enabled** (bukan vault access policy).
   - Secret: `synapse-api-key` = Primary key Synapse workspace (lihat 6.2).

> Kenapa public blob access dimatikan: data turunan SHPR tidak boleh bisa
> diakses lewat URL blob publik. Ini bukan sekadar formalitas untuk
> data yang berasal dari synergi BI/BPS.

### 6.2 Synapse

1. Create Synapse workspace > `ws-projectcloud`, di `rg-projectcloud`.
2. Spark pool > `sparkpc`:
   - Node size: **Small** (DS3 v2).
   - **autoScale: min 0, max 2** - matikan saat tidak dipakai biar tidak burns credit.
   - **auto-pause: ON, delay 5 menit**.
   - Spark version: **3.4**.
   - Delta Lake: aktif (default di image Synapse).
3. Workspace > **Managed keys and API keys** > salin Primary key -> simpan
   sebagai secret `synapse-api-key` di `kv-projectcloud` (lihat 6.1).
4. Workspace > Git > link ke `hifell/ProjectCloud`, branch `main`.
   - **Root folder: biarkan kosong (repo root)** - jangan diisi `synapse/`.
     Kalau hanya `synapse/` yang di-sync, folder `scripts/` tidak ada di node
     Spark dan pipeline tidak punya kode yang bisa dipanggil.
   - **Opsional.** Kalau Git link tidak dipakai, pipeline tetap jalan lewat
     bundle repo (lihat 6.5) - tidak butuh kredensial GitHub di Azure.
5. Notebook > buat 4 dari `synapse/notebooks/`.
   - Notebook Synapse dibuat lewat UI Synapse Studio, bukan Syn git sync.
     `synapse/notebooks/*.ipynb` di repo adalah sumber isinya - salin
     manual, atau pakai `az synapse notebook import` yang membaca
     file .ipynb yang sama.
   - **Cell pertama setiap notebook adalah bootstrap** yang menarik bundle repo
     dari container `metadata` kalau repo tidak ada di node. Jangan dihapus.

### 6.3 ADF

1. Create Data Factory > `adf-projectcloud`.
2. Author > Git connection > `GitHub`, repo `hifell/ProjectCloud`, branch `main`,
   root folder `adf`.
3. Publish branch: `adf_publish` (see `adf/publish_config.json`).
4. Linked services:
   - `LS_Synapse_Workspace` - Azure Synapse Analytics (Artifacts), Managed
     Identity, dari `adf/linkedService/LS_Synapse_Workspace.json`.
   - `LS_ADLS_Bronze`, `LS_ADLS_Silver`, `LS_ADLS_Gold` - Azure Blob Storage,
     Managed Identity, satu per container (dari `adf/linkedService/`).
     Nama storage account sudah ter-render jadi `stgprojectcloud`.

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

**Status biaya per 1 Desember 2026 (14:40 UTC).** Trigger harian
`TR_Daily_Refresh` (jadwal 02:00 SE Asia) dan `TR_PROBE` sengaja di-`stop`
— keduanya `runtimeState: Stopped`. Alasannya: jadwal tersebut menyalakan
`PL_Master_Orchestration` -> Bronze/Silver/Gold di Synapse Spark, yaitu 3 node
Small selama ~30-60 menit, sementara pipeline data proyek belum pernah
berjalan dan belum tentu lolos. Bukti orkestrasi sudah ada tanpa perlu
membayar runtime: 23 pipeline run + 8 sesi Spark terbaca dari ARM secara
read-only. Menyalakan lagi cukup satu perintah:

```bash
az datafactory trigger start --factory-name adf-projectcloud \
  --resource-group rg-projectcloud --name TR_Daily_Refresh
```

Jadwal `recurrence` tetap tersimpan di ARM - menghentikan trigger tidak
menghapus konfigurasinya. Spark pool dikonfigurasi auto-pause 5 menit, jadi
runtime yang sempat menyala mati sendiri dalam 5 menit idle.

### 6.5 Role assignment (langkah yang paling sering dilewatkan)

Dua identity butuh izin data plane. Tanpa ini, notebook gagal saat mount
atau saat menulis Delta.

**A. Synapse workspace MSI**

1. Synapse `ws-projectcloud` > **Identity** > salin **Object ID** (Principal ID).
2. Storage `stgprojectcloud` > **Access control (IAM)** > Add role assignment.
3. Role: **Storage Blob Data Contributor**.
4. **Scope: pilih tiap container satu-satu** - `bronze`, `silver`, `gold`,
   `audit`, `metadata`. Jangan pilih storage account, jangan pilih subscription.

**B. ADF factory MSI**

1. ADF `adf-projectcloud` > Identity > salin Object ID.
2. Storage `stgprojectcloud` > IAM > Storage Blob Data Contributor, scope per
   5 container (sama seperti A).
3. Key vault `kv-projectcloud` > Access control > **Key Vault Secrets User**
   (ADF butuh baca `synapse-api-key` untuk linked service).

### 6.6 Bundle repo ke node Spark (biar Git link tidak wajib)

Pipeline butuh folder `scripts/` ada di node Spark. Kalau workspace Synapse
tidak di-link ke GitHub, repo dikirim sebagai tar.gz ke container `metadata`.

```bash
# Dari mesin lokal, setelah login ke subscription killian:
python3 scripts/publish_repo_bundle.py --account stgprojectcloud
```

Bundle berisi `scripts/`, `config/`, `synapse/notebooks/` - tanpa file
rahasia. Cell bootstrap pertama di setiap notebook menarik dan mengekstrak
bundle ke `/tmp/projectcloud` kalau repo tidak ditemukan di node.

Konfigurasi cloud non-secret ada di `config/cloud.json` (nama storage,
data root, container map). Env var tetap menang kalau di-set, jadi
`PROJECTCLOUD_STORAGE_ACCOUNT` di konfigurasi Spark pool opsional.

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

- Pipeline **full** (Bronze unduh 33 sumber BPS -> Silver -> Gold) belum pernah
  dijalankan end-to-end di Azure. Yang sudah terbukti: ADF factory menjalankan
  pipeline (`PL_EMPTY` run Succeeded, dipicu ScheduleTrigger) dan activity
  `SynapseNotebook` masuk runtime Synapse. Verifikasi 1 Desember 2026 (14:40 UTC):
  `PL_PROBE` **Succeeded 4x berturut-turut** (705-736 detik) setelah perbaikan ARM,
  dengan 4 sesi `nb_probe` terbentuk — jadi mekanismenya benar, tinggal disambungkan
  ke pipeline data. Yang belum: Bronze mengunduh data BPS sungguhan, dan container
  `bronze`/`silver`/`gold`/`audit` di ADLS masih 0 blob.
- 4 keputusan Gold yang menunggu tanda tangan manusia (D1-f, D2, D3/D3-g, D4)
  belum ditutup - lihat `docs/gold_human_decision_review.md`. Ini blocker
  sebelum Gold dipublikasikan ke Consumption API.
- `publicNetworkAccess: Disabled` untuk Synapse workspace **belum bisa** -
  Azure menolak dengan `PublicNetworkAccessSettingsOnlyApplicableForManagedVNet`,
  dan managed VNet tidak bisa diaktifkan setelah workspace dibuat
  (`ManagedVnetCannotBeChanged`). Workspace yang sama perlu di-recreate kalau
  opsi ini benar-benar dipakai. Penggantinya saat ini: rule `0.0.0.0/0` aktif
  (nama rule `wide`) plus rule IP tim (`clientip`).
- **Firewall Synapse harus terbuka untuk ADF.** Kalau firewall hanya
  mengizinkan IP tim, activity `SynapseNotebook` dari ADF gagal dengan
  `Operation on target <activity> failed: Processed HTTP request failed.`
  ADF memanggil endpoint Synapse dari IP Azure, bukan dari IP user, jadi
  allowlist IP tim tidak cukup. Terbukti: run `PL_PROBE` gagal 3x berturut
  dengan rule `clientip` saja, lalu setelah rule `wide` (0.0.0.0/0) dibuka
  activity masuk status `InProgress`. Kalau ini jadi temuan audit, opsi
  yang benar adalah private endpoint / managed VNet, bukan firewall IP.
