# Laporan Langkah 3: Machine Learning & Analitik di Azure (Azure ML + Spark ML + MLflow)

**Tanggal:** 8 Desember 2026  
**Target Rubrik:** Aspek 5 — *Machine Learning & Analitik* (Spark ML/MLflow, Feature Store, Experiment Tracking)  
**Resource Group:** `rg-projectcloud` (`francecentral`)

---

## 1. Tujuan
Memindahkan dan melengkapi kapabilitas ML/MLOps ke layanan *native* Azure agar memenuhi indikator Aspek 5:
1. **Azure Machine Learning Workspace (`aml-projectcloud`)** untuk *experiment tracking* (MLflow) dan *Model Registry*.
2. **Feature Store / Feature Table (Delta)** di ADLS Gen2 (`stgprojectcloud/gold/feature_store/ihpr_features`).
3. **Model di Spark ML (`pyspark.ml`) + MLflow** melalui notebook di Synapse Spark (`ws-projectcloud` / `sparkpc`).

---

## 2. Apa yang Dikerjakan & Dibangun

### A. Provisioning Azure Machine Learning (`aml-projectcloud`)
* **Template ARM:** [ml/aml_workspace_deploy.json](file:///d:/Semester%205/TCBA/ProjectCloud/ml/aml_workspace_deploy.json)
* **Resource Terdeploy di `rg-projectcloud`:**
  * Workspace: **`aml-projectcloud`** (SKU `Basic`, `francecentral`, *System-assigned Managed Identity* aktif)
  * Terhubung ke resource yang sudah ada (hemat biaya): Storage `stgfuncsihmi`, Key Vault `kv-projectcloud`, Application Insights `func-ihmi`.
  * **MLflow Tracking URI:**
    `azureml://francecentral.api.azureml.ms/mlflow/v1.0/subscriptions/6a6d3716-66d0-4178-a69b-3f8b54e83365/resourceGroups/rg-projectcloud/providers/Microsoft.MachineLearningServices/workspaces/aml-projectcloud`

### B. Notebook Spark ML + Feature Table + MLflow (`nb_ml_spark_mlflow`)
* **File di Repo:** [synapse/notebooks/nb_ml_spark_mlflow.ipynb](file:///d:/Semester%205/TCBA/ProjectCloud/synapse/notebooks/nb_ml_spark_mlflow.ipynb)
* **Sudah di-import ke `ws-projectcloud`:** dengan nama **`nb_ml_spark_mlflow`** (attached ke `sparkpc`).
* **Alur di dalam notebook:**
  1. **Feature Table (Delta):** Membaca `gold_price_index.parquet`, membuat fitur lag & rolling (`lag_1_index`, `lag_2_index`, `lag_4_index`, `rolling_mean_4q`, `qoq_diff_1`, `target_h1`), lalu menyimpannya sebagai tabel Delta ke `abfss://gold@stgprojectcloud.dfs.core.windows.net/feature_store/ihpr_features`.
  2. **Spark ML Pipeline (`pyspark.ml`):** Melakukan *temporal split* (`year < 2025` vs `year >= 2025`), `VectorAssembler`, `StandardScaler`, dan melatih `LinearRegression` (Ridge L2, `elasticNetParam=0.0`, `regParam=1.0` & `10.0`).
  3. **MLflow Experiment Tracking:** Mencatat parameter, metrik (`MAE`, `RMSE`, `R2`), artefak model `mlflow.spark.log_model`, model Spark terbaik disimpan ke `gold/ml_models/spark_ridge_h1`, dan bukti + metrik run ditulis ke `audit/ml_spark_mlflow_evidence.json`. Model Champion produksi (`scikit-learn`) terdaftar di Azure ML Model Registry `aml-projectcloud` sebagai `ihpr-champion-h1`, `ihpr-champion-h2`, `ihpr-champion-h4` — Synapse Spark tidak punya MLflow tracking server, jadi registrasi model dilakukan di AML, bukan MLflow Registry.

---

## 3. Langkah Eksekusi di Synapse Studio
Untuk menjalankan training & mencatat experiment run:
1. Buka **Synapse Studio (`ws-projectcloud`) → Develop → Notebooks → `nb_ml_spark_mlflow`**.
2. Pastikan **Attach to: `sparkpc`** (dan pastikan tidak ada session Spark lain yang sedang aktif agar tidak terkena batas kuota 12 vCore).
3. *(Opsional)* Set `AML_MLFLOW_URI` ke tracking URI `aml-projectcloud` di atas jika ingin log langsung masuk ke Azure ML Studio, lalu klik **Run all**.
