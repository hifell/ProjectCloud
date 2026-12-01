# Dokumentasi Kerja Anggota 2 — Data Analyst & Frontend Developer

Folder ini berisi dokumentasi, laporan progres per tahap, hasil eksplorasi data,
spesifikasi indikator/KPI, serta catatan integrasi dashboard untuk **Anggota 2**
pada proyek **Indonesia Housing Market Intelligence & Decision Support System**.

Referensi kontrak data dari Anggota 1 & Anggota 3:
- [anggota_2_data_handoff.md](../anggota_2_data_handoff.md)
- [gold_final_data_dictionary.md](../gold_final_data_dictionary.md)
- [gold_dashboard_mapping.md](../gold_dashboard_mapping.md)
- [anggota_3_ml_handoff.md](../anggota_3_ml_handoff.md)

---

## Status Progres Per Tahap (Seluruh Tahap Selesai)

| Tahap | Ruang Lingkup | Status | Dokumen Laporan | Artefak Kode / Data |
|---|---|---|---|---|
| **Tahap 1** | Setup Environment, Verifikasi Data Gold & API Lokal | **Selesai** | [laporan_tahap_1_setup_dan_verifikasi.md](laporan_tahap_1_setup_dan_verifikasi.md) | [verify_api_live.py](../../analysis/verify_api_live.py) |
| **Tahap 2** | Eksplorasi & Analisis Data (EDA) 10 Tabel Gold | **Selesai** | [laporan_tahap_2_eda_dan_analisis.md](laporan_tahap_2_eda_dan_analisis.md) | [eda_gold_layer.py](../../analysis/eda_gold_layer.py), [eda_summary.json](../../analysis/outputs/eda_summary.json) |
| **Tahap 3** | Penentuan Indikator Harga, Tren & Spesifikasi KPI | **Selesai** | [laporan_tahap_3_indikator_dan_kpi.md](laporan_tahap_3_indikator_dan_kpi.md), [kontrak_api_prediksi_anggota_3.md](kontrak_api_prediksi_anggota_3.md) | [compute_indicators.py](../../analysis/compute_indicators.py), [indicators_tahap_3.json](../../analysis/outputs/indicators_tahap_3.json) |
| **Tahap 4** | Desain Visualisasi, Dashboard & Frontend Website | **Selesai** | [laporan_tahap_4_frontend_dashboard.md](laporan_tahap_4_frontend_dashboard.md) | [frontend/](../../frontend/), [export_dashboard_aggregates.py](../../analysis/export_dashboard_aggregates.py) |
| **Tahap 5** | Integrasi API Data & API Prediksi Azure Functions | **Selesai** | [laporan_tahap_5_integrasi_api.md](laporan_tahap_5_integrasi_api.md) | [verify_stage5_integration.py](../../analysis/verify_stage5_integration.py), [staticwebapp.config.json](../../frontend/public/staticwebapp.config.json) |
| **Integrasi** | Penggabungan Live 3 Layanan (Gold + ML Anggota 3 + Frontend) | **Selesai** | [laporan_integrasi_dashboard_ml.md](laporan_integrasi_dashboard_ml.md) | [verify_full_integration_3services.py](../../analysis/verify_full_integration_3services.py), [integration_3services_report.json](../../analysis/outputs/integration_3services_report.json) |

---

## Cara Menjalankan Ulang Skrip Verifikasi, Analisis & Dashboard

Pastikan menggunakan interpreter Python yang memiliki `pandas`, `pyarrow`, dan `numpy`
(pada environment lokal saat ini: `D:\anaconda3\python.exe`):

```powershell
# 1. Selftest rute Gold API (14 rute)
& "D:\anaconda3\python.exe" scripts\gold_api.py --selftest

# 2. Verifikasi HTTP live Gold API (12 endpoint)
& "D:\anaconda3\python.exe" analysis\verify_api_live.py

# 3. Jalankan EDA menyeluruh pada 10 tabel Gold Parquet
& "D:\anaconda3\python.exe" analysis\eda_gold_layer.py

# 4. Hitung dan validasi seluruh indikator Tahap 3
& "D:\anaconda3\python.exe" analysis\compute_indicators.py

# 5. Ekspor agregat JSON untuk frontend dashboard
& "D:\anaconda3\python.exe" analysis\export_dashboard_aggregates.py

# 6. Uji integrasi end-to-end Tahap 5 (Gold API :8080 <-> Vite Proxy :5173)
& "D:\anaconda3\python.exe" analysis\verify_stage5_integration.py

# 7. Jalankan layanan lokal secara interaktif (setelah merge dengan branch Anggota 3)
& "D:\anaconda3\python.exe" scripts\gold_api.py --serve --port 8080
& "D:\anaconda3\python.exe" -m prediction_api.app --host 127.0.0.1 --port 8081
cd frontend; npm run dev
```
