# Indeks Dokumentasi Proyek — Indonesia Housing Market Intelligence (IHMI)

Dokumen di dalam folder `docs/` dikelompokkan berdasarkan pemilik dan fungsinya agar mudah
ditelusuri oleh tim maupun reviewer. File-file di root `docs/` dipertahankan pada jalurnya
karena direferensikan langsung oleh skrip validator dan pipeline di `scripts/` dan `ml/`.

---

## 1. Handoff Antar Anggota (Wajib Dibaca)

| Dokumen | Target Pembaca | Isi |
|---|---|---|
| [anggota_2_data_handoff.md](anggota_2_data_handoff.md) | Anggota 2 | Kontrak akses 10 tabel Gold, relasi join anti-fanout, contoh query, dan batas agregasi |
| [anggota_3_ml_handoff.md](anggota_3_ml_handoff.md) | Anggota 3 | Kontrak fitur & target prediksi IHPR, 6 jebakan filter, aturan split time-based |
| [gold_final_data_dictionary.md](gold_final_data_dictionary.md) | Semua Anggota | Kamus data lengkap seluruh kolom, tipe data, % NULL, dan provenance 10 tabel Gold |
| [data_distribution_policy.md](data_distribution_policy.md) | Semua Anggota | Kebijakan lisensi & distribusi repo private untuk data BI, BPS, dan BP Tapera |

---

## 2. Dokumentasi Anggota 1 — Data Engineering (Raw → Bronze → Silver → Gold)

- **Ringkasan, Arsitektur Cloud & Panduan Pipeline:**
  - [cloud_architecture.md](cloud_architecture.md) — Arsitektur Azure Cloud (ADLS Gen2 5 container, Synapse Spark `sparkpc`, ADF, Key Vault, Consumption API) di region `France Central`
  - `cloud_templates/` — Template linked service Azure (`LS_Synapse_Spark.json`) tanpa secret
  - [person_1_completion_report.md](person_1_completion_report.md) — Ringkasan penyelesaian Anggota 1 & item deferred ke Azure cloud
  - [local_pipeline_guide.md](local_pipeline_guide.md) — Cara menjalankan pipeline lokal, idempotensi, backup
  - [local_pipeline_test_report.md](local_pipeline_test_report.md) — Laporan pengujian pipeline end-to-end
- **Desain, Kontrak & Keputusan Gold Layer:**
  - [gold_layer_design.md](gold_layer_design.md), [gold_data_contracts.md](gold_data_contracts.md), [gold_join_matrix.md](gold_join_matrix.md), [gold_quality_rules.md](gold_quality_rules.md)
  - [gold_dashboard_mapping.md](gold_dashboard_mapping.md) — Dokumen desain awal pemetaan panel dashboard
  - [gold_decision_freeze.md](gold_decision_freeze.md), [gold_open_decisions.md](gold_open_decisions.md), [gold_human_decision_review.md](gold_human_decision_review.md)
  - [gold_implementation_plan.md](gold_implementation_plan.md), [gold_implementation_readiness_report.md](gold_implementation_readiness_report.md), [gold_pre_freeze_audit.md](gold_pre_freeze_audit.md)
- **Audit Sumber & Silver Layer:**
  - [Source_Registry.md](Source_Registry.md), [Dataset_Decision.md](Dataset_Decision.md), [Ingestion_Feasibility.md](Ingestion_Feasibility.md), [Data_Audit_Report.md](Data_Audit_Report.md), [Data_Dictionary.md](Data_Dictionary.md)
  - [Silver_Layer_Notes.md](Silver_Layer_Notes.md), [Silver_Final_Assessment.md](Silver_Final_Assessment.md), [silver_remediation_report.md](silver_remediation_report.md), [silver_backlog_remediation_report.md](silver_backlog_remediation_report.md), [silver_readiness_for_gold.md](silver_readiness_for_gold.md)

---

## 3. Dokumentasi Anggota 2 — Data Analyst & Frontend Developer

Seluruh dokumen kerja Anggota 2 tersusun rapi di subfolder [anggota_2/](anggota_2/):

- [anggota_2/README.md](anggota_2/README.md) — Indeks & status progres Tahap 1–5 + Integrasi
- [anggota_2/laporan_tahap_1_setup_dan_verifikasi.md](anggota_2/laporan_tahap_1_setup_dan_verifikasi.md) — Verifikasi environment, 10 tabel Gold, & API lokal
- [anggota_2/laporan_tahap_2_eda_dan_analisis.md](anggota_2/laporan_tahap_2_eda_dan_analisis.md) — Hasil EDA seluruh 10 tabel Gold & uji anti-fanout
- [anggota_2/laporan_tahap_3_indikator_dan_kpi.md](anggota_2/laporan_tahap_3_indikator_dan_kpi.md) — Katalog 25 KPI, momentum 17 kota, 4 kuadran 38 provinsi, & temuan QA Kep. Riau
- [anggota_2/kontrak_api_prediksi_anggota_3.md](anggota_2/kontrak_api_prediksi_anggota_3.md) — Kontrak final API Prediksi Anggota 2 ↔ Anggota 3
- [anggota_2/laporan_tahap_4_frontend_dashboard.md](anggota_2/laporan_tahap_4_frontend_dashboard.md) — Arsitektur frontend website & 5 modul dashboard
- [anggota_2/laporan_tahap_5_integrasi_api.md](anggota_2/laporan_tahap_5_integrasi_api.md) — Integrasi API Gold & Prediksi, uji E2E, dan catatan rencana deploy yang dikoreksi setelahnya
- [anggota_2/laporan_integrasi_dashboard_ml.md](anggota_2/laporan_integrasi_dashboard_ml.md) — Laporan uji live 3 layanan sekaligus (Gold + ML + Frontend)
- [anggota_2/figures/arsitektur_end_to_end_ihmi.jpg](anggota_2/figures/arsitektur_end_to_end_ihmi.jpg) — Diagram arsitektur sistem end-to-end (Lokal hingga Azure Cloud)

---

## 4. Dokumentasi Anggota 3 — Data Scientist & ML/Backend Engineer

Dokumentasi ML & Prediction API tersimpan berdekatan dengan artefak ML dan adapter Azure-nya:

- [../azure_prediction_api/README.md](../azure_prediction_api/README.md) — Dokumentasi lengkap IHPR Prediction API (FastAPI + Azure Functions Python v2)
- [../data/ml/dataset_summary.md](../data/ml/dataset_summary.md) — Ringkasan dataset fitur & panel bersih
- [../data/ml/model_summary.md](../data/ml/model_summary.md) — Ringkasan training, perbandingan model, evaluasi final test vs Naive Persistence
- [../data/ml/retraining_summary.md](../data/ml/retraining_summary.md) — Ringkasan evaluasi drift & rekomendasi retraining
- [../data/ml/retraining_cycles/cycles_summary.md](../data/ml/retraining_cycles/cycles_summary.md) — Ringkasan retraining walk-forward multi-siklus (5 origin quarter, metrik per siklus per horizon)

---

## 5. Dokumen Laporan Akhir Tim

- [../Laporan Akhir.md](../Laporan%20Akhir.md) & `../FinalProject_2026ganjil_Background-Theory_A_6.pdf` — Draft bab latar belakang & teori laporan akhir tim.