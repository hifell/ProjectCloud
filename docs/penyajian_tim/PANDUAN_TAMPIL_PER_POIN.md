# Panduan Slide per Poin Penilaian RPS — Cara Buka & Tampilkan di Azure

> Setiap poin di `RPS TCBA Esign Valid.pdf` Bagian C.2 punya satu slide.
> Slide ini berisi: **buka apa di portal Azure → klik apa → angka yang harus
> muncul → perintah terminal untuk verifikasi ulang**.
>
> Semua angka di bawah sudah diverifikasi live pada **9 Desember 2026**
> (subscription `Azure for Students`, resource group `rg-projectcloud`).
>(cmd pakai `az` CLI 2.93 — sudah terpasang di mesin.)

---

## Ringkas: Peta Poin → Resource Azure

| # | Poin Penilaian | Bobot | Resource yang dibuka |
|---|---|---|---|
| 1 | Desain Arsitektur (E2E) | 20% | `adf-projectcloud` + diagram |
| 2 | Implementasi Data Ingestion & Storage | 15% | `stgprojectcloud` + `adf-projectcloud` |
| 3 | Query & Transformasi (Lakehouse/Delta) | 10% | `ws-projectcloud` (SQL) + `stgprojectcloud` (Delta) |
| 4 | Streaming / Near Real-Time | 10% | `asa-ihmi-stream` + `ehns-ihmi-projectcloud` |
| 5 | Machine Learning & Analitik | 10% | `aml-projectcloud` + `ws-projectcloud` (notebook) |
| 6 | Visualisasi & BI | 5% | `func-ihmi` (browser) |
| 7 | Keamanan & Governance | 10% | `kv-projectcloud` + RBAC + `func-ihmi` |
| 8 | Observabilitas & Biaya | 10% | `law-projectcloud` + `budget-rg-projectcloud` |
| 9 | Dokumentasi & Presentasi | 5% | Repo GitHub + `docs/` |

---

## Poin 1 — Desain Arsitektur (E2E), bobot 20%

**Yang ditampilkan:** diagram alur Bronze → Silver → Gold → BI, plus daftar
pipeline ADF dan status run terakhir.

**Buka di portal:**
1. `portal.azure.com` → cari **"adf-projectcloud"** → **Open**
2. Menu **Author** → **Pipelines** → terlihat 3 pipeline:
   `PL_EndToEnd`, `PL_GoldOnly`, `PL_SilverStream`
3. Klik **PL_EndToEnd** → tab **Monitoring** → lihat run terakhir **Succeeded**
4. Menu **Author** → **Triggers** → `TR_Daily_Refresh` (Started),
   `TR_Silver_5Min` (Stopped, jendela 5 menit sudah lewat),
   `TR_Blob_Arrival` (Stopped — Event Grid tidak dukung HNS, lihat catatan)

**Angka yang harus muncul di slide:**
- 3 pipeline, 3 trigger, 3 notebook Silver/Gold/Stream di `ws-projectcloud`
- 7 notebook total di workspace Synapse
- Pipeline `PL_EndToEnd` punya 6 activity, semua Succeeded

**Verifikasi terminal:**
```bash
az datafactory pipeline list --factory-name adf-projectcloud \
  --resource-group rg-projectcloud --query "[].name" -o tsv
az datafactory activity-run query-by-pipeline-run \
  --factory-name adf-projectcloud --resource-group rg-projectcloud \
  --subscription 6a6d3716-66d0-4178-a69b-3f8b54e83365 \
  --run-id <runId> --last-updated-after 2020-01-01T00:00:00Z \
  --last-updated-before 2030-01-01T00:00:00Z \
  --query "[].{n:activityName,s:status}" -o tsv
```

**Komponen relevan yang ditampilkan:** ingestion, lakehouse, ML, BI,
observability — semuanya nyambung, tidak ada komponen ornamental.

---

## Poin 2 — Implementasi Data Ingestion & Storage, bobot 15%

**Yang ditampilkan:** dua jalur ingestion (batch + stream), dan 6 container
ADLS dengan isinya.

**Buka di portal:**
1. Cari **"stgprojectcloud"** → **Open** → menu **Containers**
2. Kelihat 6 container dan jumlah blob-nya:
   | Container | Blob | Isi |
   |---|---|---|
   | bronze | 49 | file mentah Bank Indonesia (PDF, XLSX, ZIP) + manifest |
   | silver | 966 | tabel Delta parquet (bank_indonesia, bp_tapera, ...) |
   | gold | 53 | feature store, ml_models, tabel Gold |
   | audit | 29 | bukti JSON (evidence ML, audit Delta, snapshot) |
   | metadata | 13 | metadata & manifest |
   | synapse | 7 | artefak SQL Synapse |
3. Klik container **bronze** → lihat file asli:
   `shpr_series_2026Q3.xlsx`, `SHPR_Tw_III_2026.pdf`, `manifest.json`
4. Menu **Access keys (ADLS Gen2)** — kolom **Hierarchical namespace** = Enabled

**Batch pipeline:** `adf-projectcloud` → `PL_EndToEnd` → activity
`Download_All_Sources` (activity #1 dari 6).

**Stream pipeline:** `asa-ihmi-stream` → output ke container `bronze`,
path `stream_agg/{date}/{time}` (lihat Poin 4).

**Angka yang harus muncul:** 6 container, 966 blob Silver, 49 blob Bronze,
hierarchical namespace aktif, blob public access = Disabled, TLS 1.2.

**Verifikasi terminal:**
```bash
for c in bronze silver gold audit metadata synapse; do
  echo -n "$c: "
  az storage blob list --account-name stgprojectcloud \
    --container-name $c --auth-mode login --query "length(@)" -o tsv
done

az rest --method get --url \
"https://management.azure.com/subscriptions/$SUB/resourceGroups/rg-projectcloud/providers/Microsoft.Storage/storageAccounts/stgprojectcloud?api-version=2023-01-01" \
  --query "{tls:properties.minimumTlsVersion,pub:properties.allowBlobPublicAccess,hns:properties.isHnsEnabled,https:properties.supportsHttpsTrafficOnly}"
```

---

## Poin 3 — Query & Transformasi (Lakehouse/Delta), bobot 10%

**Yang ditampilkan:** schema-on-read (external table), Delta ACID
(time travel + MERGE + OPTIMIZE), dan query yang jalan.

**Buka di portal:**
1. Cari **"ws-projectcloud"** → **Open** → menu **SQL** (Serverless SQL)
2. Tab **Data** → database **ihmi_gold_db** → lihat 10 tabel `ext_*`:
   `ext_dim_geo`, `ext_dim_period`, `ext_dim_wilayah_successor`,
   `ext_gold_geography_exceptions`, `ext_gold_housing_backlog`,
   `ext_gold_housing_condition`, `ext_gold_price_growth`,
   `ext_gold_price_index`, `ext_gold_socioeconomic`,
   `ext_gold_supply_project_latest`
3. Tab **External content** / **Views** → 4 view `vw_silver_*_delta`
   (baca Delta langsung via OPENROWSET)
4. Menu **Monitor** → **SQL requests** → lihat query `ext_gold_price_index`
   yang jalan

**Delta ACID — buktinya di ADLS:**
```bash
# Time travel: Delta log versioning
az storage blob list --account-name stgprojectcloud --container-name silver \
  --auth-mode login --prefix "bank_indonesia/fact_price_growth/_delta_log" \
  --query "[].name" -o tsv
# hasilnya: 00000000000000000000.json ... 00000000000000000009.json (10 versi)
```
- **Time travel** → `_delta_log` 10 versi + `VERSION AS OF` dipakai di notebook
- **MERGE** → activity ADF `Delta_Merge_TimeTravel`
- **OPTIMIZE ZORDER** → `optimized: True` di `silver/stream/stream_delta_audit.json`

**Query demo siap pakai:** `sql/synapse_demo_queries.sql` (sudah diarahkan ke
`ihmi_gold_db` + `ext_*`, bukan database legacy `ihmi_sql`).

```bash
python3 scripts/synapse_sql_query.py --file sql/synapse_demo_queries.sql
```

---

## Poin 4 — Streaming / Near Real-Time, bobot 10%

**Yang ditampilkan:** Event Hub → Stream Analytics (event-time windowing) →
ADLS → Spark Delta merge. Ini poin yang paling kelihatan bedanya dari batch.

**Buka di portal:**
1. Cari **"ehns-ihmi-projectcloud"** → **Open** → **Event Hubs** →
   `eh-housing-events`
2. Cari **"asa-ihmi-stream"** → **Open**
   - Tab **Overview**: `jobState: Stopped` (dihentikan setelah uji, hemat biaya),
     `lastOutputEventTime: 2026-12-08T09:05:00Z`
   - Tab **Inputs** → `eh-housing-events` (Stream, JSON, Event Hub namespace
     `ehns-ihmi-projectcloud`)
   - Tab **Outputs** → `adls-bronze-stream` → container `bronze`,
     path `stream_agg/{date}/{time}`, `lastOutputEventTime: 09:04:00Z`
   - Tab **Query** → inilah bukti **event-time semantics**:
     ```sql
     SELECT System.Timestamp() AS window_end_event_time,
            province_code, province_name, building_type,
            COUNT(*) AS event_count,
            AVG(CAST(price_index_est AS float)) AS avg_price_index,
            SUM(CAST(units_sold AS bigint)) AS total_units_sold
     INTO [adls-bronze-stream]
     FROM [eh-housing-events] TIMESTAMP BY event_time
     GROUP BY province_code, province_name, building_type,
              TumblingWindow(minute, 1);
     ```
     `TIMESTAMP BY event_time` = event-time, bukan processing-time.
     `TumblingWindow(minute, 1)` = windowing.
     `eventsOutOfOrderPolicy: Adjust`, `eventsLateArrivalMaxDelayInSeconds: 60`
     = out-of-order & late arrival ditangani.
3. `adf-projectcloud` → **Pipelines** → `PL_SilverStream` → activity
   `Silver_Stream_Notebook` → Spark Delta MERGE ke `silver/stream/`

**Bukti Delta merge + quality check** (`silver/stream/stream_delta_audit.json`):
```json
{
  "window_id": "20261208T170000Z",
  "window_start": "17:00:00Z", "window_end": "17:05:00Z",
  "status": "OK", "row_count_after": 1508, "optimized": true,
  "batches_rejected": 0,
  "time_travel": {"version_before_last": 1, "rows_at_version_before_last": 1188,
                  "rows_at_latest": 1508}
}
```

**Trigger 5 menit:** `TR_Silver_5Min` (ScheduleTrigger, `frequency: Minute`,
`interval: 5`) — 23 run **Succeeded** semua. Sekarang `Stopped` karena
jendelanya (15:41Z–17:11Z) sudah habis.

**Exactly-once:** Delta MERGE bersifat idempotent (MERGE by key), bukan
exactly-once Event Hubs — jangan klaim "exactly-once" di slide. Klaim yang
aman: *"idempotent merge + checkpoint + quality check (batches_rejected)"*.

---

## Poin 5 — Machine Learning & Analitik, bobot 10%

**Yang ditampilkan:** feature store (Delta), model Champion di Azure ML Model
Registry, notebook Spark ML, dan pipeline retraining.

**Buka di portal:**
1. Cari **"aml-projectcloud"** → **Open** → menu **Models** → 3 model:
   - `ihpr-champion-h1` (Ridge alpha=1.0, exp2_compact_broad)
   - `ihpr-champion-h2`
   - `ihpr-champion-h4`
   Versi 1, tag: `horizon`, `selection=expanding_window_cv_train_only`,
   `target_vintage=2026Q3`
2. Menu **Compute** → **Spark** → pool `sparkpc` (3 node, Small, auto-pause 5 menit)
3. `ws-projectcloud` → menu **Notebooks** → `nb_ml_spark_mlflow` → **Run** untuk
   melihat pipeline ML (hemat: pakai run lewat ADF, bukan klik manual)

**Feature store** — di ADLS container `gold`:
```
gold/feature_store/ihpr_features/     ← Delta table + _delta_log
gold/ml_models/spark_ridge_h1/         ← model Spark terbaik
```

**Bukti eksekusi ML** (`audit/ml_spark_mlflow_evidence.json`):
```json
{
  "spark_model_saved": true,
  "train_rows": 572, "test_rows": 432,
  "runs": [{"alpha": 1.0, "rmse": 0.8101, "mae": 0.5804, "r2": 0.9823},
           {"alpha": 10.0, "rmse": 1.8700, "mae": 1.3140, "r2": 0.9056}],
  "mlflow_runs": [
    {"run_name": "sparkml_ridge_a1_h1",
     "params": {"horizon":"1","regParam":"1.0","n_features":"6"},
     "metrics": {"mae":0.5804,"r2":0.9823,"rmse":0.8101}},
    {"run_name": "sparkml_ridge_a10_h1",
     "params": {"horizon":"1","regParam":"10.0","n_features":"6"},
     "metrics": {"mae":1.3140,"r2":0.9056,"rmse":1.8700}}
  ],
  "mlflow_tracking_uri": "file:///mnt/var/hadoop/tmp/.../mlruns",
  "registry_status": "tidak_didaftarkan_di_mlflow_registry_tanpa_tracking_server",
  "champion_registry": "Azure ML Model Registry aml-projectcloud: ihpr-champion-h1/h2/h4"
}
```

> **Catatan jujur untuk slide:** Synapse Spark **tidak punya** MLflow tracking
> server (`mlflowTrackingUri: null` di workspace), jadi model **tidak bisa**
> terdaftar di MLflow Model Registry. Yang terdaftar adalah **Azure ML Model
> Registry**. Jangan tulis "MLflow Model Registry" di slide.

**Retraining (5 siklus walk-forward)** — issue #2 di GitHub, masih OPEN:
| Horizon | Siklus | MAE Kandidat | MAE Naive | Menang vs Naive |
|---|---|---|---|---|
| h=1 | 5 | 0,4248 | 0,4397 | 4/5 |
| h=2 | 5 | 0,7328 | 0,7810 | 2/5 |
| h=4 | 5 | 1,0954 | 1,3793 | 4/5 |

- `auto_promoted = False`, Champion tidak disentuh
- Drift terdeteksi di 4 fitur: `bi_qoq_pct`, `bi_yoy_pct`, `index_value`,
  `rolling_mean_bi_qoq_4q`
- Job `promote-pr` hanya jalan kalau dispatch manual + `promote_candidate_dir`

```bash
gh issue view 2 --repo hifell/ProjectCloud
```

---

## Poin 6 — Visualisasi & BI, bobot 5%

**Yang ditampilkan:** dashboard interaktif di browser + data dari lakehouse.

**Buka di portal:**
1. Cari **"func-ihmi"** → **Open** → menu **Overview** → klik **URL**
   → `https://func-ihmi.azurewebsites.net/`
2. Dashboard: filter per kota, filter horizon (h1/h2/h4), kartu KPI,
   grafik harga & backlog

**API yang menopang dashboard (semua live, HTTP 200):**
```bash
curl -s https://func-ihmi.azurewebsites.net/api-gold/health
# {"status":"ok","service":"gold-api-local","tables":[10 tabel Gold]}

curl -s https://func-ihmi.azurewebsites.net/api-predict/health
# {"status":"ok","service":"ihpr-prediction-api",
#  "models_loaded":{"h1":true,"h2":true,"h4":true},
#  "valid_cities_count":17,"errors":[]}

curl -s https://func-ihmi.azurewebsites.net/api-predict/forecast/monitoring
# drift terdeteksi + baseline vs window sekarang
```

**Deploy web:** Function App **Consumption Plan (Y1 / Dynamic)** —
`az appservice plan list -g rg-projectcloud` → SKU `Y1`, tier `Dynamic`.
Sekali bayar per eksekusi, bukan per jam.

---

## Poin 7 — Keamanan & Governance, bobot 10%

**Yang ditampilkan:** managed identity (tanpa password di repo), RBAC
per-container, enkripsi, Key Vault.

**Buka di portal:**
1. Cari **"kv-projectcloud"** → **Open** → menu **Access policies** (empty,
   karena pakai RBAC) / **Roles** → ada role
2. Cari **"stgprojectcloud"** → **Access control (IAM)** → bisa filter
   scope ke per-container:
   ```bash
   for c in bronze silver gold; do
     echo -n "$c: "
     az role assignment list --scope \
     "/subscriptions/$SUB/resourceGroups/rg-projectcloud/providers/Microsoft.Storage/storageAccounts/stgprojectcloud/blobServices/default/containers/$c" \
     --query "[].roleDefinitionName" -o tsv
   done
   ```
   → `Storage Blob Data Contributor` per container (least-privilege)
3. `ws-projectcloud` → **Access control (IAM)** → Synapse MSI punya role
4. `adf-projectcloud` → **Manage identities** → System-assigned MSI aktif

**Managed identity aktif (tanpa secret di repo):**
| Resource | Identity type | Principal ID |
|---|---|---|
| `ws-projectcloud` | SystemAssigned | `dec2ba6a-16a8-4c93-ab2a-02dd2d324f1e` |
| `adf-projectcloud` | SystemAssigned | `1f2c3564-378b-42cb-a51b-87972e859516` |
| `asa-ihmi-stream` | SystemAssigned | `55f97d04-fb82-44a8-8e57-76378f9f6a70` |

Semua ADF linked service pakai `authenticationType: ManagedIdentity` /
`authentication: MSI` — **nol password atau connection string di repo**.

**Enkripsi & jaringan:**
```bash
# stgprojectcloud
supportsHttpsTrafficOnly = True
allowBlobPublicAccess     = False
minimumTlsVersion         = TLS1_2
isHnsEnabled              = True

# kv-projectcloud
enableRbacAuthorization   = True
enableSoftDelete          = True
```

**Audit trail:** `law-projectcloud` → **AuditEvent** KeyVault (5 baris),
plus `source_row_key` / `source_file` / `retrieved_at_utc` di 10 tabel Gold,
plus `gold_fingerprint.json` (SHA-256) di container `audit`.

---

## Poin 8 — Observabilitas & Biaya, bobot 10%

**Yang ditampilkan:** log terpusat di Log Analytics + budget + alert + cost
optimization.

**Buka di portal:**
1. Cari **"law-projectcloud"** → **Open** → menu **Logs** → jalankan query:
   ```kusto
   AzureDiagnostics
   | summarize c=count() by Category, ResourceProvider
   | order by c desc
   ```
   Hasil (terverifikasi 2026-12-09):
   ```
   ActivityRuns  | MICROSOFT.DATAFACTORY | 204
   PipelineRuns  | MICROSOFT.DATAFACTORY | 115
   TriggerRuns   | MICROSOFT.DATAFACTORY |  21
   AuditEvent    | MICROSOFT.KEYVAULT    |   5
   ```
   Plus `SynapseRbacOperations` (terisi).
2. Diagnostic settings terpasang (bisa dicek di tiap resource → **Diagnostic
   settings**):
   | Resource | Nama setting | Kategori |
   |---|---|---|
   | `adf-projectcloud` | `diag-adf-to-law` | ActivityRuns, PipelineRuns, TriggerRuns, AllMetrics |
   | `ws-projectcloud` | `diag-synapse-to-law` | SynapseRbacOperations, GatewayApiRequests, BuiltinSqlReqsEnded, Integration*Runs, SynapseLinkEvent |
   | `asa-ihmi-stream` | `diag-asa-to-law` | Execution, Authoring, AllMetrics |
   | `kv-projectcloud` | `diag-kv-to-law` | AuditEvent, AllMetrics |
   | `stgprojectcloud` | `diag-stg-to-law` | AllMetrics (blob log category tidak didukung di akun HNS) |
   | `func-ihmi` | `diag-func-to-law` | AllMetrics |
   | `func-ihmi-predict` | `diag-funcpredict-to-law` | AllMetrics |
3. **Cost Management + Billing** → **Budgets** → `budget-rg-projectcloud`
   - Amount **50 EUR** (bukan $50 — currency EUR)
   - Periode 2026-12-01 s/d 2027-12-01, timeGrain Monthly
   - Current spend **19,04 EUR**, forecast **62,64 EUR**
   - Alert email aktif: 50% Actual, 80% Actual, 100% Forecasted

**Alert yang aktif vs tidak (jujur, jangan klaim lebih):**
- **Aktif:** budget alert 3 level (50% Actual, 80% Actual, 100% Forecasted) ke
  email tim, plus Smart Detector *Failure Anomalies* bawaan Azure pada
  `func-ihmi` & `func-ihmi-predict`.
- **Belum bisa dibuat:** Azure Monitor *metric alert* dan *scheduled query rule*
 secara manual. Subscription `Azure for Students` menolak pembuatan resource alert
  dengan policy region:
  `RequestDisallowedByAzure ... This policy maintains a set of best available regions`.
  Jadi jangan tulis "semua alert aktif" di slide.

**Cost optimization aktif:**
- Spark pool `sparkpc`: 3 node Small, **auto-pause 5 menit** (idle = biaya 0)
- `TR_Silver_5Min` & `asa-ihmi-stream`: Stopped setelah uji
- `func-ihmi`: Consumption Plan Y1 (bayar per eksekusi)
- `TR_Daily_Refresh`: Started, harian 02:00 WIB (jadwal produksi)
- Budget 50 EUR = pagar atas yang dijaga manual (Azure budget alert butuh
  address email valid yang sudah dikonfigurasi)

> **Jujur soal forecast:** forecast 62,64 EUR **melewati** budget 50 EUR.
> Ini karena sisa hari bulan ini masih banyak. Jangan klaim "biaya di bawah
> budget" di slide. Klaim yang aman: *"budget alert aktif di 50/80/100%,
> spend aktual 19 EUR, auto-pause & consumption plan menekan biaya idle."*

**Lineage/provenance:**
- `source_row_key`, `source_file`, `retrieved_at_utc` di 10 tabel Gold
- `gold_fingerprint.json` (SHA-256), `gold_validation.json` (132 PASS)
- `_delta_log` Delta versioning per tabel

---

## Poin 9 — Dokumentasi & Presentasi, bobot 5%

**Yang ditampilkan:** repo dokumentasi lengkap + deck presentasi.

**Buka (bukan Azure):**
1. Repo private `hifell/ProjectCloud` branch `main`
2. Folder `docs/`:
   - `bab3_dan_bab4_laporan.md` — BAB 3 (metodologi) & BAB 4 (hasil)
   - `cloud_architecture.md` — arsitektur cloud
   - `inventaris_azure_projectcloud.md` — inventaris resource
   - `_archive/data_distribution_policy.md` — kebijakan distribusi data
   - `compliance_data_governance.md` — governance
   - `penyajian_tim/` — deck 16 slide + NARASI + 30 Tanya Jawab + BUKTI
3. Root: `README.md` (panduan setup), `requirements.txt`
4. `.vscode/tasks.json` — task pytest, deploy notebook, query Synapse

**Reproducibility (30% bobot lain):**
```bash
git clone https://github.com/hifell/ProjectCloud.git   # repo private, ask akses
cd ProjectCloud
pip install -r requirements.txt
PYTHONPATH=. python3 -m pytest tests/ -q      # 72 passed
python3 scripts/validate_deploy_artifacts.py  # OK: 3 pipeline, 3 trigger
python3 scripts/validate_gold.py              # 132 PASS / 0 WARNING / 0 FAIL
python3 scripts/gold_contract_consistency_check.py   # TOTAL 23 | PASS 23 | FAIL 0
```

---

## Checklist Sebelum Presentasi

```bash
# 1. API hidup
curl -s -o /dev/null -w "%{http_code}\n" https://func-ihmi.azurewebsites.net/api-predict/health  # 200

# 2. Pipeline terakhir sukses
az datafactory pipeline-run query-by-factory --factory-name adf-projectcloud \
  --resource-group rg-projectcloud --last-updated-after 2026-12-01T00:00:00Z \
  --last-updated-before 2030-01-01T00:00:00Z --query "[].{p:pipelineName,s:status}"

# 3. Bukti ML ada & terbaru
az storage blob list --account-name stgprojectcloud --container-name audit \
  --auth-mode login --prefix "ml_spark_mlflow_evidence.json" \
  --query "[].{n:name,lm:properties.lastModified}" -o table

# 4. Budget masih aman
az rest --method get --url \
"https://management.azure.com/subscriptions/$SUB/providers/Microsoft.Consumption/budgets/budget-rg-projectcloud?api-version=2023-05-01" \
  --query "{spend:currentSpend.amount,forecast:forecastSpend.amount,notif:notifications}"
```

## Yang JANGAN diklaim di Slide

| Jangan tulis | Tulis yang benar |
|---|---|
| "Terdaftar di MLflow Model Registry" | "Terdaftar di **Azure ML Model Registry** (`aml-projectcloud`)" |
| "Exactly-once streaming" | "Idempotent Delta MERGE + checkpoint + quality check" |
| "Trigger berjalan tiap 5 menit" | "Trigger 5 menit dibuktikan 23× Succeeded, sekarang Stopped (jendela habis)" |
| "Budget $50" | "Budget **50 EUR**" |
| "Semua alert aktif" | "Budget alert 50/80/100% aktif; **metric alert storage belum ada**" |
| "Biaya di bawah budget" | "Spend aktual 19 EUR, forecast 62,6 EUR" |
| "69 test" / "45 test" | "**72 test** passed" |

## Catatan Teknis yang Might Dosen Tanya

1. **`TR_Blob_Arrival` tidak bisa jalan.** Storage `stgprojectcloud` adalah
   ADLS Gen2 dengan hierarchical namespace, dan Event Grid tidak dukung
   blob event di HNS. Trigger ini **Stopped** dan hanya sisa desain —
   jalur streaming yang benar Event Hub → Stream Analytics → ADLS → Spark Delta.
2. **Synapse SQL ada 2 database.** `ihmi_sql` (legacy, 8 tabel tanpa prefix)
   dan `ihmi_gold_db` (canonical, 10 `ext_*` + 4 view Delta). Yang dipakai
   semua query dan Power BI adalah `ihmi_gold_db`.
3. **`azure/adf/trigger/TR_Blob_Arrival.json` masih di repo** walau tidak
   bisa dipakai — konsisten dengan status Azure, tapi jangan dipakai sebagai
   bukti streaming.
4. **Spark batch = 12 core limit di workspace.** Import notebook dengan
   `--executor-count 3` gagal ("requested 16 vcores"). Import tanpa opsi
   itu aman.
