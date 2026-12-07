# Bukti Presentasi Tim — Angka di Deck

> Setiap angka di `docs/penyajian_tim/deck.html` punya **file sumber** dan **perintah verifikasi**
> yang bisa dijalankan ulang. Verifikasi ulang: **2 Desember 2026** · repo `hifell/ProjectCloud` branch `main`.

---

## 0. Cara memverifikasi ulang

```bash
# Bukti lokal — tanpa biaya, tanpa internet
PYTHONPATH=. python3 -m pytest tests/ -q      # 45 passed (131,6 detik)
python3 scripts/validate_gold.py             # 132 PASS / 0 WARNING / 0 FAIL
python3 scripts/gold_api.py --selftest       # 14/14 OK

# Bukti cloud — read-only control plane, TIDAK menyalakan Spark, TIDAK membakar credit
az resource list --resource-group rg-projectcloud --output table
az datafactory pipeline-run query-by-factory \
  --factory-name adf-projectcloud --resource-group rg-projectcloud \
  --last-updated-after 2026-10-01T00:00:00Z --last-updated-before 2026-12-03T00:00:00Z
az datafactory trigger show --factory-name adf-projectcloud \
  --resource-group rg-projectcloud --name TR_Daily_Refresh
az storage blob list --account-name stgprojectcloud --container-name gold --auth-mode login
az synapse spark session list --resource-group rg-projectcloud \
  --workspace-name ws-projectcloud --spark-pool-name sparkpc
```

Snapshot bukti cloud: `data/audit/cloud/azure_evidence_20261201.json` (91 KB).

---

## 1. Angka utama (slide 1, 16)

| Metrik | Nilai | Sumber |
|---|---|---|
| File raw terunduh | 33 | `data/metadata/checksums.csv` |
| Ukuran raw | 167 MB | `du -sm data/raw` |
| Baris Silver | 348.117 | `data/silver/validation/silver_validation_summary.md` |
| Tabel Silver | 18 | idem |
| Baris Gold | 49.394 | `data/audit/gold/gold_build_audit.json` |
| Tabel Gold | 10 | idem |
| Ukuran Gold | 4,9 MB | idem |
| Lama build Gold | 51,85 detik | idem → `duration_seconds` |
| Uji kontrak Gold | 132 (132 PASS / 0 WARNING / 0 FAIL) | `data/audit/gold/gold_validation.json` |
| Fungsi uji pytest | 45 passed | `PYTHONPATH=. pytest tests/ -q` |
| Gold API | 13 rute, health ok | `scripts/gold_api.py` |
| Resource Azure | 5 | `az resource list` |
| Pipeline run ADF | 23 | `az datafactory pipeline-run query-by-factory` |
| Sesi Spark | 8 | `az synapse spark session list` |
| Kota cakupan BI | 17 | `data/ml/dataset_summary.md` |
| Provinsi dipetakan | 38 | `data/audit/silver_bps_validation.json` |

---

## 2. Silver — 18 tabel (slide 7)

Dibaca ulang di **Spark session baru** pada 30 November 2026 (`data/silver/validation/silver_validation_summary.md`).
Status validasi Silver: **PASS 227 · WARNING 11 · ERROR 0**.

| # | Tabel Silver | Baris | Kolom |
|---|---|---:|---:|
| 1 | bp_tapera/fact_supply_event | 274.825 | 32 |
| 2 | bp_tapera/fact_supply_project_latest | 34.470 | 34 |
| 3 | bp_tapera/fact_supply_developer_latest_state | 15.096 | 21 |
| 4 | bank_indonesia/fact_price_growth | 4.864 | 20 |
| 5 | bp_tapera/fact_supply_province_monthly_events | 3.238 | 21 |
| 6 | bp_tapera/fact_supply_regency_latest_state | 2.019 | 22 |
| 7 | dimensions/dim_geography | 3.235 | 10 |
| 8 | dimensions/dim_district | 2.682 | 12 |
| 9 | bank_indonesia/fact_price_index | 2.680 | 23 |
| 10 | bps/fact_housing_backlog | 2.212 | 28 |
| 11 | bps/fact_housing_condition | 1.148 | 17 |
| 12 | bps/fact_socioeconomic | 623 | 18 |
| 13 | bp_tapera/fact_supply_province_latest_state | 287 | 21 |
| 14 | bp_tapera/fact_supply_type_monthly_events | 147 | 19 |
| 15 | dimensions/dim_regency | 514 | 9 |
| 16 | dimensions/dim_province | 38 | 8 |
| 17 | dimensions/dim_period | 35 | 7 |
| 18 | dimensions/dim_property_type | 4 | 6 |

**Pecahan per sumber** (dipakai di chart slide 6): Tapera 7 tabel = 330.082 · Dimensions 6 tabel = 6.508 ·
Bank Indonesia 2 tabel = 7.544 · BPS 3 tabel = 3.983.

### Rekonsiliasi geografi (CACM)

| Angka | Nilai | Sumber |
|---|---|---|
| Baris karantina | 13 | `gold_geography_exceptions` |
| Total baris terdampak | 833 | `data/audit/silver_bps_validation.json` |
| Provinsi terpetakan kode resmi | 38 | idem |
| Kab/kota terpetakan kode resmi | 514 | idem |
| Kecamatan via nama + parent | 2.682 | `dim_district` |
| Jenis exception | 6 | `unmapped_truncated_source_label`, `ambiguous_multi_region`, `known_source_anomaly`, `settlement_type_not_mappable`, `unmapped_vintage_2026_renamed`, `unmatched_geography`, `aggregate_label_fragment` |

---

## 3. Gold — 10 tabel (slide 8)

Sumber: `data/audit/gold/gold_build_audit.json`.

| Tabel Gold | Baris | Kolom | Status keputusan |
|---|---:|---:|---|
| dim_geo | 3.235 | 21 | `approved_contract_D1f` |
| dim_wilayah_successor | 32 | 16 | `approved_contract_D1` |
| dim_period | 117 | 12 | `approved_contract_D1` |
| gold_price_index | 2.680 | — | approved A |
| gold_price_growth | 4.864 | — | `approved_contract_D4` |
| gold_housing_backlog | 2.212 | — | `approved_contract_D2` |
| gold_housing_condition | 1.148 | — | approved D |
| gold_socioeconomic | 623 | — | approved E |
| gold_supply_project_latest | 34.470 | 34 | `approved_contract_D3_D3g` |
| gold_geography_exceptions | 13 | — | karantina |
| **Total** | **49.394** | | |

`dim_wilayah_successor` 32 baris = 26 `ganti_kode` + 3 `label_pemendekan` +
2 `ganti_nama_gabungan_tanpa_kode_terpisah` + 1 `ganti_nama_metadata_saja`.

---

## 4. Empat keputusan governance — sudah ditandatangani (slide 9)

Keputusan D1-f, D2, D3/D3-g, dan D4 disetujui manusia pada 2026-12-07. Setelah
disetujui, keempatnya naik ke `approved_contract_*` pada kolom `decision_status`
setiap tabel Gold, dan validator kini **132 PASS / 0 WARNING / 0 SKIPPED / 0 FAIL**.

| ID | Isu | Keputusan manusia | Efek ke data |
|---|---|---|---|
| D1-f | Primary key final `dim_geo` | disetujui — `geo_key` surrogate per `key_basis` | 3.235/3.235 unik, 0 NULL |
| D2 | Kontrak backlog: `geography_status`, `coverage_denominator`, `coverage_note` | disetujui | tidak mengubah data |
| D3 / D3-g | Tabel proyek supply + kosakata `metric_basis` | disetujui | `latest_recorded_state_not_stock` |
| D4 | Aturan anomali rebase 2002–2018 | disetujui | 16 baris Samarinda, `is_forecasting_eligible=False` |

Tertutup: 16 butir checklist P1–P16 di `docs/gold_human_decision_review.md` sudah
dicentang semua. Cross-document consistency check: **23/23 PASS**.

### Idempotensi

| Artefak | Membuktikan |
|---|---|
| `data/metadata/checksums.csv` | 33 file sumber tak berubah tiap run |
| `data/audit/gold/silver_content_fingerprint.json` | 18/18 tabel Silver identik baseline |
| `data/audit/gold/gold_fingerprint.json` | sha256 file + konten stabil |
| `data/audit/gold/gold_build_audit.json` | baris, kolom, sha256, lama build |
| `data/audit/gold/gold_pipeline_runs.csv` | urutan, durasi, status tiap tahap |
| `data/audit/gold/silver_digest.json` | 420 file digest Silver |
| `backups/ProjectCloud_gold_<ts>/` | artefak lama tersimpan |

Tiga run berurutan: **G rebuild** identik · **H rebuild** identik · **I tanpa `--force`** → SKIP build.

### Regresi backlog: 16/17

1 FAIL pada `data/audit/backlog_regression_report.json`. Penyebab: **baseline pembanding dibuat
sebelum remediasi CACM**, sedangkan Silver dibangun ulang 30 November 2026 dengan registry CACM
tertanam. 7 tabel yang "berubah" memang berubah disengaja saat CACM. Tindakan: perbarui baseline
pasca-CACM — **bukan mengubah data**.

---

## 5. Azure (slide 10)

Sumber: `data/audit/cloud/azure_evidence_20261205.json` (status run ADF, isi
container, config pool, role assignment) + snapshot sebelumnya
`data/audit/cloud/azure_evidence_20261201.json` (91 KB) + log CLI mentah di
`docs/penyajian_anggota_1/bukti/azure_cli_evidence.txt`.

| Resource | Jenis | Status |
|---|---|---|
| `stgprojectcloud` | ADLS Gen2 / HNS / LRS | Succeeded |
| `ws-projectcloud` | Synapse workspace | Succeeded |
| `ws-projectcloud/sparkpc` | Spark pool, 3 node Small | Succeeded |
| `kv-projectcloud` | Key Vault (RBAC) | Succeeded |
| `adf-projectcloud` | ADF factory | Succeeded |

Artefak ADF: **4 linked service · 3 dataset · 5 pipeline · 2 trigger · 4 notebook**.
Pipeline run: **23** total — `PL_EMPTY` 8 Succeeded · `PL_SMOKE` 8 Failed · `PL_PROBE` 4 Succeeded + 3 Failed.
Sesi Spark: **8** (4 `nb_smoke` + 4 `nb_probe`).

### Pipeline data proyek — sudah jalan di Azure (5 Desember 2026)

| Run id | Pipeline | Activity | Status |
|---|---|---|---|
| `7cf2ff46-f07f-11f1-a1b7-105107154b0e` | `PL_EndToEnd` | `Download_All_Sources` | Succeeded |
| `7cf2ff46-f07f-11f1-a1b7-105107154b0e` | `PL_EndToEnd` | `Verify_Checksum` | Succeeded |
| `7cf2ff46-f07f-11f1-a1b7-105107154b0e` | `PL_EndToEnd` | `Build_Silver` | Succeeded |
| `9e62b730-f083-11f1-9c7c-105107154b0e` | `PL_GoldOnly` | `Build_Gold` | Succeeded |

| Container | Blob | Isi |
|---|---:|---|
| bronze | 38 | file sumber mentah |
| processed | 33 | CSV turunan |
| metadata | 13 | bundle repo + manifest checksum |
| silver | 160 | 18 tabel Delta |
| gold | 11 | 10 tabel Parquet + penanda direktori |
| audit | 23 | log, fingerprint, laporan validasi |

Bukti itu bukan klaim: status di atas dibaca per activity dari
`az datafactory activity-run query-by-pipeline-run`, jumlah blob dibaca ulang dari
ADLS, dan semuanya tersimpan di `data/audit/cloud/azure_evidence_20261205.json`.

Trigger `TR_Daily_Refresh` dijadwalkan 02:00 WIB (`SE Asia Standard Time`) dan sekarang
berada dalam keadaan **Started** — pipeline harian berjalan otomatis.

Verifikasi otomatis (2026-12-07): trigger jadwal dengan `startTime` di masa depan
menjalankan `PL_EndToEnd` penuh dan **Succeeded** dengan
`invokedBy.invokedByType = ScheduleTrigger`:

| Run id | Pipeline | Pemicu | Status | Aktivitas |
|---|---|---|---|---|
| `01ce9e44-bd84-45cf-86db-82a20dce6ac2` | `PL_EndToEnd` | `ScheduleTrigger` | **Succeeded** | Download_All_Sources → Verify_Checksum → Build_Silver → Build_Gold, semua Succeeded |

Repo bundle di ADLS (`metadata/repo/projectcloud.tar.gz`) sudah memuat versi `scripts/_gold_build.py`
terbaru, jadi pipeline harian memakai kode Gold yang sama dengan repo lokal.

---

## 6. Analisis Anggota 2 (slide 12, 13)

Sumber: `analysis/outputs/indicators_tahap_3.json`, `analysis/outputs/eda_summary.json`,
`analysis/outputs/integration_3services_report.json`.

### KPI makro (2026Q3)

| Metrik | Nilai | Catatan |
|---|---|---|
| Indeks nasional TOTAL | 111,02 | basis 2018=100, vintage 2026Q3 |
| Indeks 2019Q1 | 100,94 | periode pertama seri TOTAL, vintage 2026Q3 |
| Perubahan sejak 2019Q1 | **+9,99%** | 111,02 ÷ 100,94 − 1 — badge KPI dashboard |
| Perubahan kumulatif 2022Q2→2026Q3 | +5,5% | rasio index NASIONAL, dari `indicators_tahap_3.json` |
| YoY | +0,6% | diturunkan dari rasio index NASIONAL |
| QoQ | +0,12% | idem |
| Backlog 1 nasional | 12,39% | 9,29 juta RT — bukan milik sendiri |
| Backlog 2 nasional | 24,03% | 18,01 juta RT — rumah tidak layak huni |

Verifikasi: `gold_price_index.parquet` filter `area=NASIONAL, building_type=TOTAL, vintage=2026Q3`
→ 31 baris, 2019Q1 = 100,94 … 2026Q3 = 111,02.

### 4 kuadran kebijakan — 38 provinsi

Median pembagi: backlog 1 = **10,88%** · backlog 2 = **24,80%**.

| Kuadran | Jumlah | Contoh provinsi |
|---|---:|---|
| Q1 — Tekanan Ganda | 10 | DKI Jakarta, Kep. Riau, Jawa Barat, Sumatera Selatan, Kalimantan Tengah, Kalimantan Selatan, Papua, Papua Selatan, Papua Barat, Papua Barat Daya |
| Q2 — Tekanan Kepemilikan Urban | 9 | Sumatera Barat, Sumatera Utara, Riau, Kalimantan Timur, Kalimantan Utara, Sulawesi Utara, DI Yogyakarta, Aceh, Gorontalo |
| Q3 — Tekanan Kualitas Hunian | 9 | Sulawesi Tengah, Jambi, Bengkulu, Kep. Bangka Belitung, Papua Tengah, Nusa Tenggara Timur, Lampung, Sulawesi Barat, Papua Pegunungan |
| Q4 — Relatif Terkendali | 10 | Banten, Maluku, Bali, Sulawesi Selatan, Jawa Tengah, Jawa Timur, Nusa Tenggara Barat, Kalimantan Barat, Sulawesi Tenggara, Maluku Utara |

Cakupan backlog 2026: **496/514** kab/kota valid + **18 NULL** untuk backlog 1 (**NULL bukan 0**) ·
**514/514** valid untuk backlog 2.

### Momentum 17 kota BI (2022Q2→2026Q3)

Rezim momentum: **13 stabil (moderat) · 3 menguat (ekspansif) · 1 terkontraksi**.
Tertinggi: **Pontianak +12,40%** · terendah: **Manado +0,66%**. Terkrontraksi: **Yogyakarta**
(YoY −0,05%).

| Kota | Kumulatif | YoY | QoQ | Indeks 2026Q3 | Rezim |
|---|---:|---:|---:|---:|---|
| Pontianak | 12,40% | 1,49% | 1,01% | 121,97 | Stabil |
| Batam | 10,46% | 1,96% | 0,35% | 112,74 | Stabil |
| Pekanbaru | 10,04% | 3,64% | 0,39% | 120,09 | Menguat |
| Yogyakarta | 5,80% | −0,05% | 0,41% | 114,92 | Terkrontraksi |
| Medan | 5,53% | 1,57% | 0,32% | 117,91 | Menguat |
| Banjarmasin | 5,36% | 1,54% | 0,07% | 111,38 | Menguat |
| Balikpapan | 5,02% | 1,20% | 0,07% | 107,65 | Stabil |
| Padang | 4,73% | 0,75% | −0,03% | 109,51 | Stabil |
| Bandung | 4,42% | 0,96% | 0,17% | 111,28 | Stabil |
| Samarinda | 4,38% | 0,79% | 0,67% | 109,85 | Stabil · anomali sumber |
| Denpasar | 4,31% | 0,78% | 0,41% | 106,48 | Stabil |
| Bandar Lampung | 4,20% | 0,15% | 0,15% | 105,63 | Stabil |
| Makassar | 4,18% | 0,53% | 0,11% | 111,05 | Stabil |
| Palembang | 4,01% | 0,06% | 0,00% | 108,62 | Stabil |
| Semarang | 3,42% | 0,64% | 0,16% | 106,47 | Stabil |
| Surabaya | 2,41% | 0,16% | 0,04% | 108,61 | Stabil |
| Manado | 0,66% | 0,15% | −0,12% | 113,05 | Stabil |

### Supply Tapera

| Metrik | Nilai |
|---|---|
| Proyek tercatat | 34.470 |
| Proyek segar (≤ 12 bulan) | 18.109 (52,5%) |
| Proyek stale (> 12 bulan) | 16.361 |
| Pengembang unik | 14.622 |
| Dom. rumah tapak | 99,04% (34.139 tapak · 331 susun) |
| Rentang `state_as_of` | 2020-06 s.d. 2026-11 |
| Baris `regency_code` NULL | 10 |
| Cakupan provinsi | 38/38 (Kep. Riau = 461 proyek) |

**Semantik:** `is_stock_snapshot = False` — status terakhir tercatat per proyek, **bukan** stok
rumah tersedia, tidak boleh dibagi terhadap backlog rumah tangga.

### Uji integrasi

`analysis/outputs/integration_3services_report.json` → `status: PASS`.
Layanan diuji: `gold_api:8090`, `prediction_api:8081`, `vite_frontend:5173`.
Uji anti-fanout: **6/6 PASS** pada 10 tabel Gold (`eda_summary.json` → `join_integrity`).

---

## 7. Model ML (slide 14, 15)

Sumber: `data/ml/model_metrics.json`, `data/ml/model_summary.md`.

| Horizon | Champion | Train | Test | MAE model | MAE naive | RMSE model | RMSE naive |
|---|---|---:|---:|---:|---:|---:|---:|
| h=1 | `Ridge_a1` (α=1) | 650 | 126 | 0,4966 | 0,4652 | 0,7810 | 0,7877 |
| h=2 | `Ridge_a10` (α=10) | 611 | 119 | 0,7408 | 0,7725 | 1,0735 | 1,1934 |
| h=4 | `Ridge_a10` (α=10) | 513 | 116 | 0,9829 | 1,3056 | 1,3581 | 1,9491 |

**h=1 kalah MAE, menang RMSE.** h=2 dan h=4 menang di keduanya.

Protokol: expanding-window CV 4 fold pada `target ≤ 2025Q4` (2025Q1→Q2→Q3→Q4) untuk **seluruh**
pemilihan konfigurasi; test set `2026Q1–2026Q3` dievaluasi **sekali** setelah konfigurasi beku.

Cakupan test per horizon: h=1 → 16 kota · h=2 → 15 kota · h=4 → 14 kota (baris `carried_forward`
dikeluarkan). 4 tipe bangunan. Fitur: `features_lag_only.parquet` (8 fitur bersih).

Monitoring aktual: `feature_drift = drift_detected` · `performance_monitoring = warning` ·
`retraining_recommendation = keep_champion_no_new_vintage`.

### Contoh prediksi (slide 15)

| Kota | Horizon | Periode | Indeks |
|---|---:|---|---:|
| Bandung | h=4 | 2027Q3 | 112,15 |
| Samarinda | h=4 | 2027Q3 | 110,98 |
| Palembang | h=1 | 2026Q3 | 108,97 |

Semua indeks basis **2018=100, bukan Rupiah**.

---

## 8. Screenshot dashboard (slide 12, 15)

`docs/penyajian_tim/shots/dashboard-*.png` — diambil **2 Desember 2026** dari instance yang hidup
(Gold API :8090, Prediction API :8081, Vite :5173). Badge di pojok kanan atas: **`Gold API: Live`** dan
**`ML API: Live`** — keduanya hijau, artinya fetch benar-benar ke API, bukan snapshot lokal.

Regenerasi: `python3 scripts/shoot_dashboard.py`.

---

## 9. Yang masih terbuka — tidak disembunyikan

| # | Item | Status | Tindakan |
|---|---|---|---|
| 1 | Pipeline data end-to-end di Azure ADLS | sudah jalan (Bronze → checksum → Silver → Gold `Succeeded` pada 2026-12-05) | bandingkan fingerprint hasil cloud dengan lokal |
| 2 | Gold API & Prediction API → Azure Functions | sudah live di `func-ihmi` (https://func-ihmi.azurewebsites.net/) | satu origin bersama dashboard, tanpa CORS |
| 3 | Dashboard → Azure Static Web Apps | tidak dipakai — dashboard dilayani Function App yang sama | hemat biaya, satu origin |
| 4 | Baseline regresi backlog | 16/17 (1 FAIL) | perbarui baseline pasca-CACM |
| 5 | 4 keputusan governance | **selesai** — disetujui manusia 2026-12-07, validator 132 PASS / 0 WARNING | — |
| 6 | `province_code` Kepulauan Riau di `gold_supply_project_latest` | 461 baris masih `'14'` | sudah dimitigasi di dashboard (join `regency_code → dim_geo.province_code`, 38/38 provinsi akurat); perbaiki di build Gold |
| 7 | `data/processed/` | container `processed` sudah ada (33 blob), 2 skrip parsing belum jadi langkah Silver | jadikan langkah Silver tersendiri, atau upload dari mesin lokal tiap run |
| 8 | Versioning blob di akun HNS | `FeatureNotSupportedForAccount` | mitigasi belum dicari |
| 9 | Linked service tipe `AzureSynapseSpark` via ARM 2018-06-01 | tidak didukung | ganti `AzureSynapseArtifacts` + MSI |
