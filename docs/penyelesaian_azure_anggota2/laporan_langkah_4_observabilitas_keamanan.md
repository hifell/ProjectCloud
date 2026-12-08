# Laporan Langkah 4: Observabilitas, Keamanan, & Cost Management

**Tanggal:** 8 Desember 2026  
**Target Rubrik:** Aspek 7 (*Keamanan & Governance*) dan Aspek 8 (*Observabilitas & Biaya*)  
**Resource Group:** `rg-projectcloud` (`francecentral`)

---

## 1. Observabilitas & Lineage (Aspek 8)

### A. Log Analytics Workspace (`law-projectcloud`)
* **Resource:** `law-projectcloud` (SKU `PerGB2018`, retensi 30 hari, gratis 5 GB pertama/bulan).
* **Template ARM:** [docs/cloud_templates/observability_budget_deploy.json](file:///d:/Semester%205/TCBA/ProjectCloud/docs/cloud_templates/observability_budget_deploy.json).

### B. Diagnostic Settings Terpasang
Seluruh layanan inti kini mengirimkan log dan metrik ke `law-projectcloud`:
1. **`adf-projectcloud` (`diag-adf-to-law`):** `ActivityRuns`, `PipelineRuns`, `TriggerRuns`, `AllMetrics`.
2. **`ws-projectcloud` (`diag-synapse-to-law`):** `SynapseRbacOperations`, `GatewayApiRequests`, `BuiltinSqlReqsEnded`.
3. **`asa-ihmi-stream` (`diag-asa-to-law`):** `Execution`, `Authoring`, `AllMetrics`.
4. **`kv-projectcloud` (`diag-kv-to-law`):** `AuditEvent`, `AllMetrics`.
5. **Application Insights & Alert Rules (`func-ihmi` & `func-ihmi-predict`):** sudah aktif memantau HTTP latency & *Failure Anomalies*.

### C. Lineage & Provenance
* Tercatat lewat `source_row_key`, `source_file`, `retrieved_at_utc` pada seluruh 10 tabel Gold, `gold_fingerprint.json` (SHA-256), `gold_validation.json` (132 PASS), serta `delta_log` (Delta Lake versioning).

---

## 2. Cost Management (Aspek 8)
* **Budget Terpasang:** **`budget-rg-projectcloud`** (scope `rg-projectcloud`, bulanan **\$50**, periode `2026-12-01` s/d `2027-12-01`).
* **Alert Email (`killian.schallmeiner@etu.univ-amu.fr`):**
  * **50%** (Actual)
  * **80%** (Actual)
  * **100%** (Forecasted)
* **Optimasi Biaya Aktif:**
  * Synapse Spark Pool `sparkpc`: `auto_pause = true` (5 menit).
  * ADF Trigger `TR_Daily_Refresh`: `Stopped` saat tidak demo.
  * Stream Analytics `asa-ihmi-stream`: `Stopped` setelah uji coba streaming selesai.
  * Azure Functions `func-ihmi`: `Consumption Plan (Y1)` (*pay-per-execution*).

---

## 3. Keamanan & Governance (Aspek 7)
* **Managed Identity (Tanpa Credential Hardcoded):**
  * `ws-projectcloud`, `adf-projectcloud`, `asa-ihmi-stream`, dan `aml-projectcloud` semuanya menggunakan *System-assigned Managed Identity*.
* **RBAC Least-Privilege:**
  * `ws-projectcloud` & `adf-projectcloud` diberi role `Storage Blob Data Contributor` **terbatas per container** (`bronze`, `silver`, `gold`, `metadata`, `processed`, `audit`) pada `stgprojectcloud`.
* **Enkripsi & Akses Jaringan:**
  * `stgprojectcloud`: `minimumTlsVersion = TLS1_2`, `https-only = true`, `allow-blob-public-access = false`, enkripsi storage aktif (`serverEncrypted: true`).
  * `kv-projectcloud`: Azure Key Vault aktif untuk manajemen secret & enkripsi.
