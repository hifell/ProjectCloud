# Laporan Langkah 1: Lakehouse (Schema-on-Read, External Tables, Delta `MERGE` & Time Travel)

**Tanggal:** 8 Desember 2026  
**Target Rubrik:** Aspek 3 — *Query & Transformasi (Lakehouse/Delta)*  
**Resource Group / Workspace:** `rg-projectcloud` / `ws-projectcloud` (`stgprojectcloud`)

---

## 1. Tujuan
Melengkapi implementasi Lakehouse di Azure Synapse Analytics (`ws-projectcloud`) agar memenuhi seluruh indikator Aspek 3:
1. **Schema-on-Read & External Tables** melalui **Synapse Serverless SQL Pool (`Built-in`)** terhadap 10 tabel Gold Parquet dan tabel Silver Delta di ADLS Gen2 (`stgprojectcloud`).
2. **Delta Lake ACID, `MERGE INTO`, dan Time Travel** melalui **Synapse Spark Pool (`sparkpc`)** tanpa mengubah tabel Silver produksi.

---

## 2. Apa yang Dikerjakan

### A. Pembuatan Script Serverless SQL (`Schema-on-Read` & External Tables)
* **File di Repo:** [synapse/sql/01_serverless_lakehouse.sql](file:///d:/Semester%205/TCBA/ProjectCloud/synapse/sql/01_serverless_lakehouse.sql)
* **Isi Script:**
  1. Membuat database `ihmi_gold_db`, `MASTER KEY`, dan `DATABASE SCOPED CREDENTIAL SynapseManagedIdentity` (autentikasi Managed Identity).
  2. Membuat `EXTERNAL DATA SOURCE`:
     * `ds_gold_adls` → `abfss://gold@stgprojectcloud.dfs.core.windows.net`
     * `ds_silver_adls` → `abfss://silver@stgprojectcloud.dfs.core.windows.net`
  3. Membuat `EXTERNAL FILE FORMAT`: `fmt_parquet` (`PARQUET`) dan `fmt_delta` (`DELTA`).
  4. Membuat **10 External Tables** (kolom dan tipe data diselaraskan dengan skema aktual file `.parquet` Gold):
     * `dbo.ext_dim_geo`
     * `dbo.ext_dim_period`
     * `dbo.ext_dim_wilayah_successor`
     * `dbo.ext_gold_geography_exceptions`
     * `dbo.ext_gold_housing_backlog`
     * `dbo.ext_gold_housing_condition`
     * `dbo.ext_gold_price_growth`
     * `dbo.ext_gold_price_index`
     * `dbo.ext_gold_socioeconomic`
     * `dbo.ext_gold_supply_project_latest`
  5. Membuat **4 Schema-on-Read Views (`OPENROWSET` format `DELTA`)** membaca langsung container `silver`:
     * `dbo.vw_silver_bi_shpr_index_delta` (`bank_indonesia/fact_price_index`)
     * `dbo.vw_silver_bi_shpr_growth_delta` (`bank_indonesia/fact_price_growth`)
     * `dbo.vw_silver_bps_backlog_delta` (`bps/fact_housing_backlog`)
     * `dbo.vw_silver_tapera_supply_delta` (`bp_tapera/fact_supply_project_latest`)
  6. Menyertakan query verifikasi jumlah baris dan query join analitik (`ext_gold_price_index` + `ext_dim_geo` + `ext_dim_period`).

### B. Pembuatan Notebook Delta Lake (`MERGE INTO` & Time Travel)
* **File di Repo:** [synapse/notebooks/nb_delta_merge_timetravel.ipynb](file:///d:/Semester%205/TCBA/ProjectCloud/synapse/notebooks/nb_delta_merge_timetravel.ipynb)
* **Isi Notebook:**
  1. **Initial Load (Version 0):** Membaca 1.000 baris sampel dari `silver/bp_tapera/fact_supply_project_latest` lalu menyimpannya ke tabel Delta terisolasi `abfss://silver@stgprojectcloud.dfs.core.windows.net/demo_ihmi_supply_delta` (tabel produksi tetap utuh).
  2. **ACID Upsert (`MERGE INTO` -> Version 1):** Membuat data staging berisi 5 pembaruan baris yang ada (`WHEN MATCHED THEN UPDATE` pada `subsidi_terjual` dan `state_as_of`) serta 2 proyek baru (`WHEN NOT MATCHED THEN INSERT *`).
  3. **Audit Riwayat (`DESCRIBE HISTORY`):** Menampilkan versi transaksi, operasi (`WRITE`, `MERGE`), dan `operationMetrics`.
  4. **Time Travel (`versionAsOf`):** Membandingkan jumlah baris dan nilai kolom antara `version 0` (1.000 baris) dan `version 1` (1.002 baris), lalu menyimpan bukti JSON ke `abfss://audit@stgprojectcloud.dfs.core.windows.net/delta_merge_timetravel_evidence.json`.

---

## 3. Apa yang Sudah Dilakukan di Azure (`ws-projectcloud`)
1. **Upload SQL Script:** Script `01_serverless_lakehouse.sql` berhasil diunggah ke Synapse Workspace `ws-projectcloud` dengan nama **`sql_serverless_lakehouse`** (`az synapse sql-script create`).
2. **Import Notebook Spark:** Notebook `nb_delta_merge_timetravel.ipynb` berhasil di-import ke `ws-projectcloud` dan di-attach ke Spark pool `sparkpc` dengan nama **`nb_delta_merge_timetravel`** (`az synapse notebook import`).

---

## 4. Langkah Eksekusi & Verifikasi di Synapse Studio
Karena eksekusi query SQL Serverless dan Spark Pool dilakukan melalui Synapse Studio (dan untuk menjaga kontrol biaya Spark `sparkpc`):
1. Buka **Azure Synapse Studio** (`ws-projectcloud`).
2. Masuk ke menu **Develop → SQL scripts → `sql_serverless_lakehouse`**, pastikan **Connect to: `Built-in`**, lalu klik **Run** untuk membuat database `ihmi_gold_db`, 10 External Tables, dan 4 Delta Views (ambil screenshot hasil query verifikasi).
3. Masuk ke menu **Develop → Notebooks → `nb_delta_merge_timetravel`**, pastikan **Attach to: `sparkpc`**, lalu klik **Run all** untuk mengeksekusi `MERGE INTO`, `DESCRIBE HISTORY`, dan *Time Travel* (ambil screenshot output dan cek file `delta_merge_timetravel_evidence.json` di container `audit`).
