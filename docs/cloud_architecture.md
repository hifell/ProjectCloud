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
| Spark Pool | `sparkpc` | fixed 3 node Small, auto-pause 5 menit, Delta aktif | killian |
| Data Factory | `adf-projectcloud` | Orkestrasi pipeline | killian |
| Consumption App | `app-consumption` | Y1 - Consumption Functions | killian |
| Container | `bronze` | 33 file sumber mentah | ADLS |
| Container | `silver` | 18 tabel Delta | ADLS |
| Container | `gold` | 10 tabel Parquet | ADLS |
| Container | `audit` | Log, fingerprint, laporan validasi | ADLS |
| Container | `metadata` | source registry + manifest checksum | ADLS |
| Container | `processed` | CSV turunan hasil parsing workbook | ADLS |
| Container | `synapse` | filesystem default workspace Synapse | ADLS |

Kenapa 7 container, bukan 3: Bronze/Silver/Gold adalah layer Medallion (§2.3.4),
sedangkan `audit` dan `metadata` adalah artefak operasional, `processed` menampung
CSV turunan yang tidak bisa direkonstruksi dari file mentah (hasil parsing
workbook BPS dan backlog SP2026), dan `synapse` dipakai Synapse sebagai
filesystem default workspace. Pemisahan ini membuat lifecycle policy bisa
diterapkan terpisah - layer data immutable membeku setelah 90 hari, sementara
`audit`/`metadata`/`processed` tetap ditulis setiap run.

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
Spark. Karena Bronze dibaca library file biasa, file-nya disalin dari ADLS ke
disk lokal node lebih dulu - bukan dibaca langsung lewat `abfss://` (lihat §2).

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

Di cloud, posisi folder data di-override lewat environment variable
`PROJECTCLOUD_DATA_ROOT`, dan isinya disalin dua arah antara ADLS dan disk
lokal node:

```
/tmp/projectcloud/data/raw       <-> abfss://bronze@stgprojectcloud.dfs.core.windows.net
/tmp/projectcloud/data/processed <-> abfss://processed@...
/tmp/projectcloud/data/silver    <-> abfss://silver@...
/tmp/projectcloud/data/gold      <-> abfss://gold@...
/tmp/projectcloud/data/audit     <-> abfss://audit@...
/tmp/projectcloud/data/metadata  <-> abfss://metadata@...
```

Penyalinan dilakukan oleh `scripts/_adls_io.py` (helper Hadoop FileSystem API
di dalam JVM, dipanggil lewat py4j), bukan lewat mount FUSE.

Perubahan di kode hanya 3 baris per file library:

```python
# scripts/_pipeline_lib.py, scripts/_silver_lib.py, scripts/_gold_lib.py
DATA = Path(os.environ.get("PROJECTCLOUD_DATA_ROOT") or (ROOT / "data"))
```

Lokal tetap `<repo>/data` karena env var tidak di-set. Tidak ada `if cloud`
di mana pun - logika bisnis identik.

### Kenapa file disalin, bukan di-mount?

Dua alasan, keduanya berakar pada JAVA di image Spark Synapse.

**Alasan pertama: `synapseutils` tidak ada.** Rancangan awal memakai mount
FUSE lewat `synapseutils`. Package itu tidak pernah ada di PyPI publik dan
tidak tersedia di feed Synapse, jadi `pip install synapseutils` selalu gagal.
Mencoba memasangkannya lewat `az synapse spark pool update --library-requirements`
justru membuat pool berstatus `Failed`. Since itu mount FUSE ditinggalkan,
dan file disalin lewat Hadoop FileSystem API yang memang sudah tersedia
di dalam Spark.

**Alasan kedua: Spark menulis di node yang berbeda.** Kalau Silver/Gold
menulis lewat Spark ke path mount, file part-nya muncul di node executor,
sedangkan driver mencarinya di disk sendiri - driver lalu melaporkan
"tidak ada file csv hasil tulis". Copy-in/copy-out lewat driver menyelesaikan
masalah itu: pipeline Silver/Gold dijalankan sebagai **subproses Spark mode
`local`**, jadi driver dan executor satu proses dan file part-nya langsung
terlihat.

---

## 3. Yang berubah di kode, dan yang tidak

### Berubah

| File | Perubahan | Alasan |
|---|---|---|
| `scripts/_pipeline_lib.py` | `DATA` dari env var; `curl()` punya fallback `urllib` | Image Synapse Spark mungkin tanpa binary `curl` |
| `scripts/_silver_lib.py` | `DATA` dari env var; `spark_session()` memaksa `spark.hadoop.fs.defaultFS=file:///` | Node Synapse menyetel `fs.defaultFS=abfss://`, sehingga file yang ditulis Spark mendarat di ADLS dan tidak terlihat driver |
| `scripts/_gold_lib.py` | `DATA` dari env var; helper `rel()` | Path di luar repo |
| `scripts/run_silver_pipeline.py` | Langkah Silver dijalankan sebagai subproses Spark mode `local` | Driver dan executor harus satu proses supaya file part yang ditulis terlihat driver |
| `scripts/run_gold_pipeline.py` | Sama | Sama |
| `scripts/validate_gold.py` | Hitungan backlog tanpa `groupby.apply(include_groups=...)` | Pandas di node Synapse lebih lama dan tidak mengenal argumen itu |
| `scripts/_adls_io.py` (baru) | Salin file ADLS <-> disk node lewat Hadoop FileSystem API | Menggantikan mount `synapseutils` yang tidak tersedia |
| `scripts/capture_cloud_evidence.py` (baru) | Kumpulkan status run ADF, isi container, config pool | Bukti eksekusi cloud yang bisa diaudit ulang |
| `scripts/audit_shpr.py` | Ditambah fungsi `main()` | Semua langkah harus punya entry point seragam |

### Tidak berubah

Seluruh logika bisnis: parsing SHPR, mapping geografi Tapera, agregasi
supply, kontrak tabel Gold, 127 uji validator. Berkas raw tidak pernah
diubah (§2.3.4).

### Empat jebakan yang sudah ditangani

**1. Subproses = session Spark baru tanpa master.**
Spark session Synapse hanya ada di proses notebook. Kalau `run_silver_pipeline.py`
memanggil `build_silver_bi.py` lewat `subprocess`, subproses itu akan membuat
session sendiri, tidak menemukan master, dan gagal. Silver dan Gold sekarang
dijalankan sebagai subproses Spark mode `local`, sehingga driver dan executor
berada di proses yang sama.

**2. Gateway PySpark diwarisi ke subproses.**
Subproses mewarisi `PYSPARK_GATEWAY_PORT` dan `PYSPARK_GATEWAY_SECRET`, lalu
tersambung ke JVM notebook dan ditolak dengan
`SparkContext.assertNoOtherContextIsRunning`. Semua variabel berawalan
`PYSPARK_` dibuang sebelum subproses dijalankan.

**3. `SPARK_HOME` dan `fs.defaultFS` bawaan node.**
`pyspark` mencari `spark-submit` lewat `SPARK_HOME`; kalau kosong, JVM tidak
pernah start (`FileNotFoundError: ././bin/spark-submit`). Node Synapse juga
menyetel `fs.defaultFS=abfss://`, sehingga file CSV hasil tulis mendarat di
ADLS dan driver melaporkan "tidak ada file csv hasil tulis". Keduanya di-override:
`SPARK_HOME=/opt/spark` dan `spark.hadoop.fs.defaultFS=file:///`.

**4. Versi pandas di node lebih lama.**
Argumen `include_groups` pada `groupby.apply()` hanya ada di pandas 2.2+.
Validator Gold ditulis ulang tanpa argumen itu supaya jalan di pandas lokal
(2.3.3) maupun pandas node.

---

## 4. Notebook Synapse

Empat notebook di `synapse/notebooks/`:

| Notebook | Activity di `PL_EndToEnd` | Isi |
|---|---|---|
| `nb_bronze_ingest.ipynb` | `Download_All_Sources` | Unduh 33 sumber -> container `bronze` |
| `nb_bronze_verify.ipynb` | `Verify_Checksum` | Gate checksum 33 file raw |
| `nb_silver_build.ipynb` | `Build_Silver` | 18 tabel Delta + `validate_silver` |
| `nb_gold_build.ipynb` | `Build_Gold` | 10 tabel Parquet + validator 127 uji |

Notebook **tidak** berisi logika bisnis - hanya menyalin file antara ADLS dan
disk node, set env var, dan memanggil script. Kalau ada bug transformasi, perbaikannya di `scripts/`, bukan di
notebook. Ini yang membuat ADF tetap sinkron dengan pipeline lokal.

### Environment variable di Synapse

| Variable | Nilai | Sumber |
|---|---|---|
| `PROJECTCLOUD_DATA_ROOT` | `/tmp/projectcloud/data` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_SPARK_MODE` | `synapse` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_STORAGE_ACCOUNT` | `stgprojectcloud` | Pipeline Spark (Configuration) |
| `PROJECTCLOUD_REPO_ROOT` | (opsional) | Pipeline Spark (Configuration) |

`PROJECTCLOUD_REPO_ROOT` opsional. Kalau diisi, itu path repo di node Spark.
Kalau tidak, notebook mencari sendiri: ia menelusuri direktori kerja dan
parent-nya untuk marker `scripts/_cloud_lib.py`, dengan kandidat
`/mnt/projectcloud/repo`, `/workspace/ProjectCloud`, `/home/code/projectcloud`.

Kalau repo tidak ditemukan, bundle `projectcloud.tar.gz` di container
`metadata` diambil dan diekstrak ke `/tmp/projectcloud`.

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
PL_EndToEnd
  |- Download_All_Sources  -> nb_bronze_ingest
  |- Verify_Checksum       -> nb_bronze_verify   (gate: checksum)
  |- Build_Silver          -> nb_silver_build     (termasuk validate_silver)
  |- Build_Gold            -> nb_gold_build       (termasuk validator 127 uji)

PL_GoldOnly
  |- Build_Gold            -> nb_gold_build

TR_Daily_Refresh -> PL_EndToEnd (harian 02:00 Asia/Jakarta)
```

`PL_GoldOnly` adalah pipeline bantu: hanya menjalankan tahap Gold dengan
memakai Silver yang sudah ada di ADLS. Dipakai saat tahap Gold perlu diulang
tanpa membayar Bronze dan Silver lagi.

Empat activity itu berantai lewat `dependsOn` dengan `dependencyConditions:
Succeeded`, jadi gate ada di dalam pipeline: Silver hanya jalan kalau checksum
Bronze cocok, Gold hanya jalan kalau Silver sukses.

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
     {"pipelineReference": {"referenceName": "PL_EndToEnd",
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
| Blob container | `bronze`, `silver`, `gold`, `audit`, `metadata`, `processed`, `synapse` | - |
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
3. Storage > Containers > buat 7: `bronze`, `silver`, `gold`, `audit`, `metadata`,
   `processed`, `synapse`.
4. Create key vault > `kv-projectcloud`, **RBAC enabled** (bukan vault access policy).
   - Secret: `synapse-api-key` = Primary key Synapse workspace (lihat 6.2).

> Kenapa public blob access dimatikan: data turunan SHPR tidak boleh bisa
> diakses lewat URL blob publik. Ini bukan sekadar formalitas untuk
> data yang berasal dari synergi BI/BPS.

### 6.2 Synapse

1. Create Synapse workspace > `ws-projectcloud`, di `rg-projectcloud`.
2. Spark pool > `sparkpc`:
   - Node size: **Small** (DS3 v2).
   - **Fixed 3 node** (Azure menolak autoScale dengan min 0, dan min 3
     membuat pool terus hidup). Yang menekan biaya adalah auto-pause.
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
Pemberian `Storage Blob Data Contributor` **hanya** di 7 container di atas,
bukan di seluruh subscription.

Budget alert di subscription: 80% dari budget bulanan, dimatikan auto-shutdown
cluster kalau lewat.

**Status biaya per 5 Desember 2026.** Trigger harian `TR_Daily_Refresh`
(jadwal 02:00 SE Asia) tetap di-`stop` — `runtimeState: Stopped` (dicek ulang
per 2026-12-05). Alasannya: jadwal tersebut menyalakan `PL_EndToEnd` ->
Bronze/Silver/Gold di Synapse Spark, yaitu 3 node Small selama ~30-60 menit
setiap hari, dan pipeline baru terbukti berhasil pada 2026-12-05, jadi
menyalakannya rutin belum diambil. Bukti orkestrasi sudah ada tanpa perlu
membayar runtime. Menyalakan lagi cukup satu perintah:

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
   `audit`, `metadata`, `processed`, `synapse`. Jangan pilih storage account,
   jangan pilih subscription.

**B. ADF factory MSI**

1. ADF `adf-projectcloud` > Identity > salin Object ID.
2. Storage `stgprojectcloud` > IAM > Storage Blob Data Contributor, scope per
   7 container (sama seperti A).

> **Penting: identitas Spark di dalam activity ADF adalah MSI ADF, bukan MSI
> workspace.** Session Spark yang dibuat activity `SynapseNotebook` ikut
> memakai identitas ADF. Kalau role ADF MSI belum ada di sebuah container,
> activity gagal dengan `403 AuthorizationPermissionMismatch`. Container
> `processed` dan `synapse` (`spark.sql.warehouse.dir` default Synapse)
> keduanya perlu role dari ADF MSI.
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

## 8. Deploy web: dashboard + API Gold + API Prediksi

Sejak 5 Des 2026 satu Azure Function App `func-ihmi` (Consumption plan,
francecentral, resource group `rg-projectcloud`) melayani tiga hal dari satu
origin:

```
https://func-ihmi.azurewebsites.net/
  /api-gold/*        -> route() milik scripts/gold_api.py
  /api-predict/*     -> ForecastService milik prediction_api/
  /<lainnya>         -> berkas statis dashboard (frontend-public/dist)
```

Frontend dan API satu origin, jadi browser tidak pernah kena CORS. Isi paket
(`scripts/deploy_function_app.py`): `host.json`, `function_app.py`, `gold_api.py`,
`_gold_lib.py`, `prediction_api/`, `static/`, `data/gold/parquet/*.parquet`,
`data/ml/`, dan `models/ihpr/`.

**Kenapa bukan Azure Static Web Apps.** Subscription ini punya policy
`sys.regionrestriction` yang hanya mengizinkan francecentral, germanywestcentral,
italynorth, switzerlandnorth, dan norwayeast. Region Static Web Apps yang
tersedia (centralus, eastus2, westus2, westeurope, eastasia) tidak ada di
daftar itu, jadi pembuatan app ditolak.

**Kenapa API Prediksi in-process, bukan Function App kedua.** Plan
`FranceCentralLinuxDynamicPlan` yang ada rusak dari sisi ARM
(`Cannot find ServerFarm with name FranceCentralLinuxDynamicPlan`), dan
pembuatan plan baru ditolak dengan `Operation cannot be completed without
additional quota`. Daripada menambah satu app lagi, logika `prediction_api/`
dipanggil langsung di dalam `azure_gold_api/function_app.py`. Efek sampingnya
bagus: satu origin, tanpa CORS, tanpa resource tambahan.

**Cara deploy.** Paket diunggah lewat Kudu API
(`POST https://func-ihmi.scm.azurewebsites.net/api/zipdeploy`) dengan header
`Authorization: Bearer <token AAD>`. `az functionapp deployment source
config-zip` **tidak boleh dipakai**: di CLI 2.93 perintah itu memasang
`WEBSITE_RUN_FROM_PACKAGE` ke URL blob tanpa mengunggah isi paket, dan hasilnya
diam-diam tidak jalan.

**Jebakan saat deploy.** Kudu membalas HTTP 400 dengan body kosong kalau remote
build Oryx gagal. Penyebabnya hampir selalu ada di `requirements.txt` — satu
versi paket yang tidak ada untuk Python 3.11 membuat `pip install` berhenti dan
seluruh deploy ditolak. Log build bisa dibaca di
`/api/deployments/<id>/log/<build-id>` pada Kudu. Contoh nyata: pin
`scipy==1.18.1` ditolak karena versi itu tidak ada untuk platform tersebut;
scikit-learn menarik scipy sendiri, jadi pin-nya cukup dihapus.

Setelah tiap deploy sukses, Kudu menulis `SCM_RUN_FROM_PACKAGE`. Setting itu
menolak deployment berikutnya, jadi hapus dulu sebelum mengunggah paket baru.

---

## 9. Reproduksi lokal vs cloud

| Aspek | Lokal | Cloud |
|---|---|---|
| Pemicu | `python3 scripts/run_silver_pipeline.py` | ADF trigger harian 02:00 |
| Penyimpanan | `<repo>/data` | ADLS Gen2 7 container |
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

## 10. Yang belum dilakukan

- Pipeline **full** sudah berjalan end-to-end di Azure (2026-12-05). Run
  `7cf2ff46-f07f-11f1-a1b7-105107154b0e`: `Download_All_Sources`,
  `Verify_Checksum`, dan `Build_Silver` `Succeeded`. Run
  `9e62b730-f083-11f1-9c7c-105107154b0e` (`PL_GoldOnly`): `Build_Gold`
  `Succeeded`. Isi ADLS: bronze 38 blob, processed 33, metadata 13, silver 160,
  gold 11, audit 23. Bukti: `data/audit/cloud/azure_evidence_20261205.json`.
- **Gold di ADLS diperbarui 2026-12-06** setelah perbaikan `province_code`
  Kepulauan Riau: 10 tabel Parquet Gold diunggah ulang ke container `gold`
  (`az storage blob upload --overwrite true`) dari build lokal yang sama
  dengan bundle repo. Verifikasi: `gold_supply_project_latest.parquet` berisi
  34.470 baris, 461 baris `regency_code` berawalan `21` dan semuanya
  `province_code = '21'` (sebelumnya `'14'`). Bukti:
  `data/audit/cloud/azure_evidence_20261206.json` (blob gold terbaru
  `2026-12-06T11:50:36Z`).
- **Tidak ada pipeline yang berjalan terjadwal.** Semua 88 run ADF yang
  tercatat sampai 2026-12-06 berstatus `Manual` - tidak ada satu pun yang
  dipicu `ScheduleTrigger`. Trigger `TR_Daily_Refresh` sengaja dibiarkan
  `Stopped` karena run harian butuh Spark runtime 3 node selama 30-60 menit.
  Jadi kalau BI, BPS, atau Tapera rilis data baru, pipeline **harus
  dijalankan manual dari ADF portal**; tidak ada pembaruan otomatis. Ini
  keputusan biaya, bukan keterbatasan teknis.
- **`PL_GoldOnly` sekarang ada di repo** (`adf/pipeline/PL_GoldOnly.json`).
  Sebelumnya pipeline ini hanya ada di Azure dan tidak pernah di-commit, jadi
  jalur Gold yang justru satu-satunya `Succeeded` tidak bisa direbuild dari
  repo. Activity-nya identik dengan `Build_Gold` di `PL_EndToEnd`.
- **Keempat notebook Synapse sudah sinkron dengan repo** (2026-12-07).
  `nb_bronze_ingest` dan `nb_bronze_verify` sebelumnya masih memakai versi
  lama yang belum punya blok auto-install `openpyxl`, sehingga jalur Bronze
  bisa gagal saat membaca workbook BI `.xlsx`. Kedua notebook di-import
  ulang lewat `az synapse notebook import`; sekarang source Azure identik
  dengan `synapse/notebooks/*.ipynb` untuk keempat notebook.
- **ADF tidak punya Git link aktif di Azure.** `repoConfiguration` pada
  factory `adf-projectcloud` bernilai null, padahal `adf/factory.json`
  mendeklarasikan GitHub `hifell/ProjectCloud`. Repo jadi sumber kebenaran
  untuk isi artifact, tapi perubahan di repo **tidak** otomatis ter-deploy ke
  Azure - notebook dan pipeline harus di-publish manual. Git sync sengaja
  tidak diaktifkan karena butuh kredensial GitHub di Azure, dan prinsip
  proyek ini adalah tidak menyimpan secret di sana.
- **CI/CD sudah punya job validasi artefak deploy.** `ci.yml` menjalankan test,
  validasi Gold, build frontend, dan (job `deploy-artifacts`) memvalidasi
  artifact ADF/Synapse/bundle lewat `scripts/validate_deploy_artifacts.py`:
  setiap pipeline harus punya activity dan `linkedServiceName`, setiap
  activity `SynapseNotebook` yang mengirim `parameters` harus cocok dengan
  sel `parameters` notebook, setiap trigger harus menunjuk pipeline yang ada
  di repo, dan notebook hasil generator harus identik dengan versi committed.
  Bundle repo juga dibangun otomatis (`publish_repo_bundle.py --build-only`).
  Yang masih manual: upload bundle ke ADLS, deploy notebook ke Synapse, dan
  deploy Function App (`az synapse notebook import`,
  `scripts/deploy_function_app.py`). Job deploy penuh tidak ditambah karena
  butuh kredensial Azure di runner dan proyek ini tidak menyimpan secret.
- **Pipeline ADF bisa dipicu lewat ARM REST, tapi `createRun` mengabaikan
  override parameter.** `POST .../pipelines/{pipeline}/createRun` bekerja dan
  pipeline jalan, namun parameter yang dikirim (`parameters` di body `createRun`)
  selalu ditimpa `defaultValue` (`1970-01-01T00:00:00Z`). Verified dengan run
  `83dff573-eb23-4b84-a477-9d61a7dabe51`. Konsekuensi: window streaming tidak
  bisa diinjeksi lewat run manual, jadi job menurunkannya sendiri dari
  processing-time (lihat `scripts/build_nb_silver_stream.py`).
- **Activity `SynapseNotebook` dengan `parameters` harus `type: "String"`.**
  Dengan `type: "Expression"` setiap run gagal dengan
  `Operation on target <activity> failed: Processed HTTP request failed.`
  A/B test: `type: "Expression"` selalu gagal, `type: "String"` dengan nilai
  base64 selalu sukses. Ini bukan masalah firewall - penyebabnya Synapse
  menolak activity parameter bertipe `Expression`.
- **`TumblingWindowTrigger` tidak bisa di-start pada subscription ini.**
  Operasi `start` selalu gagal dengan
  `Missing or invalid pipeline references for trigger <n>`. Reproduksi di
  banyak varian: pipeline minimal (activity `Wait` saja), `PL_EndToEnd`,
  dengan dan tanpa `parameters`, lewat ARM `PUT`, lewat
  `az datafactory trigger create`, dan dengan `runtimeState: "Started"` saat
  pembuatan. Yang works: `ScheduleTrigger` dengan
  `frequency: "Minute", interval: 5`. Catatan: nilai frequency `5Min`,
  `15Min`, `1Hour` ditolak (`ScheduleTriggerFrequencyNotSupported`) - harus
  `Minute`/`Hour`/`Day` dengan `interval`.
- **`BlobEventsTrigger` juga tidak bisa di-start.** `InternalServerError`
 setelah `Microsoft.EventGrid` didaftarkan (`Registered`) dan membuat
  event subscription manual ke storage account berhasil. Penyebabnya storage
  account `stgprojectcloud` adalah ADLS Gen2 (hierarchical namespace aktif),
  dan Event Grid blob event tidak mendukung HNS. Karena proyek tidak boleh
  membuat resource Azure baru (batas biaya), jalur event-driven ditutup dan
  near-real-time ditangani `TR_Silver_5Min` (ScheduleTrigger 5 menit).
- **Trigger `TR_Silver_5Min` punya jendela berbatas dan dinyalakan lewat skrip.**
  Jadwal 5 menit tanpa henti akan membakar kuota pool Spark, jadi trigger
  selalu punya `endTime`. Karena `startTime`/`endTime` immutable di ADF,
  jendela baru dibuat dengan `scripts/arm_stream_trigger.py --minutes N`
  (skrip stop, delete, buat ulang, lalu start). Contoh aktivasi 90 menit
  pada 8 Desember 2026 menghasilkan trigger run `Succeeded` pada 15:46 dan
  15:51 UTC dengan audit `window_id` `20261208T154000Z` dan `status: OK`.
- **Trigger `TR_Silver_5Min` terbukti memicu pipeline.** Run 14:45 UTC ->
  pipeline run `1bb0d40d-5266-4cf0-812e-3b12e2856d28` `Succeeded`, notebook
  melaporkan `window_id=20261208T144000Z` dan `status: OK`. Jendela trigger dibatasi
  (`startTime`/`endTime`) supaya jumlah run Synapse terkendali.
- **Pipeline ADF bisa dipicu lewat ARM REST, tapi `createRun` mengabaikan
  override parameter.** `POST .../pipelines/{pipeline}/createRun` bekerja dan
  pipeline jalan, namun parameter yang dikirim (`parameters` di body `createRun`)
  selalu ditimpa `defaultValue` (`1970-01-01T00:00:00Z`). Verified dengan run
  `83dff573-eb23-4b84-a477-9d61a7dabe51`. Konsekuensi: window streaming tidak
  bisa diinjeksi lewat run manual, jadi job menurunkannya sendiri dari
  processing-time (lihat `scripts/build_nb_silver_stream.py`).
  `az datafactory pipeline run` tidak ada di CLI 2.93 dan token data-plane
  `https://datafactory.azure.net` ditolak tenant (`AADSTS500011`), jadi ARM
  REST adalah jalur yang dipakai. Trigger `TR_Daily_Refresh` sudah
  dikembalikan ke kondisi semula (`PL_EndToEnd`, harian 02:00 WIB,
  `runtimeState: Stopped`).
- Dashboard + API Gold + API Prediksi sudah live di satu Function App (§8).
  Yang belum: langkah penghasil CSV `processed` (parsing workbook BPS dan
  backlog SP2026) belum otomatis jalan di cloud; sekarang diunggah dari mesin
  lokal. Dan trigger harian tetap `Stopped` sampai biayanya disetujui.
- Frontend publik memakai timeout health check 15 detik (sebelumnya 2,5
  detik). Dengan 2,5 detik, Function App yang baru start akan terbaca
  `offline` dan badge tampil "Mode Snapshot" padahal API-nya hidup.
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
  Catatan: pesan `Processed HTTP request failed.` juga muncul untuk activity
  yang punya `parameters` bertipe `Expression` - dua sebab berbeda dengan
  gejala yang sama, dan yang kedua adalah yang membuat run streaming
  gagal berulang. Perbaikannya ada di bullet activity parameter di atas.
