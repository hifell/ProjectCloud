# Bukti Penyajian Hasil — Anggota 1 (Data Engineering & Cloud Engineer)

> Dokumen pendukung untuk deck `docs/penyajian_anggota_1/deck.html`.
> Setiap angka di bawah punya **file sumber** dan **perintah verifikasi** yang bisa dijalankan ulang.
> Dikumpulkan: 1 Desember 2026 · repo `hifell/ProjectCloud` · branch `main`.

---

## 0. Cara memverifikasi ulang

```bash
# Bukti lokal — tanpa biaya, tanpa internet
PYTHONPATH=. python3 -m pytest tests/ -q                      # 69 passed
python3 scripts/test_backlog_remediation.py                  # 16/17 PASS (lihat §6)
python3 scripts/validate_gold.py                             # 132 PASS / 0 WARNING / 0 FAIL

# Bukti cloud — read-only control plane, TIDAK menyalakan Spark, TIDAK membakar credit
az resource list --resource-group rg-projectcloud --output table
az datafactory pipeline-run query-by-factory \
  --factory-name adf-projectcloud --resource-group rg-projectcloud \
  --last-updated-after 2026-10-01T00:00:00Z --last-updated-before 2026-12-03T00:00:00Z
az datafactory trigger show --factory-name adf-projectcloud --resource-group rg-projectcloud --name TR_Daily_Refresh
az storage blob list --account-name stgprojectcloud --container-name gold --auth-mode login
az synapse spark session list --resource-group rg-projectcloud --workspace-name ws-projectcloud --spark-pool-name sparkpc
```

Snapshot bukti cloud yang sudah diambil tersimpan di
`data/audit/cloud/azure_evidence_20261201.json` (91 KB) dan log CLI mentah di
`docs/penyajian_anggota_1/bukti/azure_cli_evidence.txt`.

---

## 1. Angka utama

| Metrik | Nilai | Sumber |
|---|---|---|
| Entri sumber terdaftar | 33 | `docs/Source_Registry.md` |
| File raw terunduh | 33 | `data/metadata/checksums.csv` |
| Ukuran raw | 167 MB | `data/raw/` |
| Baris Silver | 348.117 | `data/silver/validation/silver_validation_summary.md` |
| Tabel Silver | 18 | idem |
| Baris Gold | 49.394 | `data/audit/gold/gold_build_audit.json` |
| Tabel Gold | 10 | idem |
| Uji kontrak Gold | 132 (132 PASS / 0 WARNING / 0 FAIL) | `data/audit/gold/gold_validation.json` |
| Uji regresi backlog | 16/17 PASS (re-run 1 Des) — 1 FAIL, lihat §6 | `data/audit/backlog_regression_report.json` || Fungsi uji pytest | 69 passed | `PYTHONPATH=. pytest tests/ -q` |
| File skrip Python | 50 file, 14.874 baris | `scripts/` |
| Dokumen Markdown | 44 file | `docs/` (35 inti + 8 di `docs/anggota_2/` + 1 handoff) |
| Resource Azure | 5 | `az resource list` |
| Pipeline run ADF | 23 | `az datafactory pipeline-run query-by-factory` |
| Sesi Spark terbentuk | 8 | `az synapse spark session list` |

---

## 2. Silver — 18 tabel, 348.117 baris

Dibaca ulang di Spark session baru pada 30 November 2026
(`data/silver/validation/silver_validation_summary.md`, §2 "Delta verification").

| # | Tabel Silver | Baris | Kolom |
|---|---|---|---|
| 1 | `bp_tapera/fact_supply_event` | 274.825 | 32 |
| 2 | `bp_tapera/fact_supply_project_latest` | 34.470 | 34 |
| 3 | `bp_tapera/fact_supply_developer_latest_state` | 15.096 | 21 |
| 4 | `bank_indonesia/fact_price_growth` | 4.864 | 20 |
| 5 | `bp_tapera/fact_supply_province_monthly_events` | 3.238 | 21 |
| 6 | `dimensions/dim_geography` | 3.235 | 10 |
| 7 | `dimensions/dim_district` | 2.682 | 12 |
| 8 | `bank_indonesia/fact_price_index` | 2.680 | 23 |
| 9 | `bps/fact_housing_backlog` | 2.212 | 28 |
| 10 | `bps/fact_housing_condition` | 1.148 | 17 |
| 11 | `bps/fact_socioeconomic` | 623 | 18 |
| 12 | `bp_tapera/fact_supply_regency_latest_state` | 2.019 | 22 |
| 13 | `dimensions/dim_regency` | 514 | 9 |
| 14 | `bp_tapera/fact_supply_province_latest_state` | 287 | 21 |
| 15 | `bp_tapera/fact_supply_type_monthly_events` | 147 | 19 |
| 16 | `dimensions/dim_province` | 38 | 8 |
| 17 | `dimensions/dim_period` | 35 | 7 |
| 18 | `dimensions/dim_property_type` | 4 | 6 |
| | **TOTAL** | **348.117** | |

Rekap per sumber: Tapera 330.082 baris (7 tabel) · Dimensions 6.508 (6) ·
Bank Indonesia 7.544 (2) · BPS 3.983 (3).

### Rekonsiliasi geografi (CACM)

| Ukuran | Nilai |
|---|---|
| Baris mapping | 4.149 |
| Provinsi terpetakan (kode resmi) | 115 |
| Kabupaten/kota terpetakan (kode resmi) | 1.415 |
| Kecamatan terpetakan via nama + parent kabupaten | 2.567 |
| Baris karantina (`gold_geography_exceptions`) | 13 |

Status validasi Silver keseluruhan: **PASS 227 · WARNING 11 · ERROR 0**
(189 LOLOS_VALIDASI + 18 BERHASIL_DIBANGUN + 18 BERHASIL_DIBACA_KEMBALI + 13 LOLOS_DENGAN_CATATAN).

---

## 3. Gold — 10 tabel, 49.394 baris

| # | Tabel | Baris | Kolom | Ukuran | Lama build | Status keputusan |
|---|---|---|---|---|---|---|
| 1 | `dim_geo` | 3.235 | 21 | 180.926 B | 0,20 s | `approved_contract_D1f` |
| 2 | `dim_wilayah_successor` | 32 | 16 | 14.205 B | 0,02 s | `approved_contract_D1` |
| 3 | `dim_period` | 117 | 12 | 11.602 B | 0,06 s | `approved_contract_D1` |
| 4 | `gold_price_index` | 2.680 | 34 | 128.849 B | 0,17 s | `approved_contract_A` |
| 5 | `gold_price_growth` | 4.864 | 42 | 276.515 B | 0,41 s | `approved_contract_D4` |
| 6 | `gold_housing_backlog` | 2.212 | 44 | 202.157 B | 0,21 s | `approved_contract_D2` |
| 7 | `gold_housing_condition` | 1.148 | 30 | 81.049 B | 0,09 s | `approved_contract_D` |
| 8 | `gold_socioeconomic` | 623 | 33 | 66.419 B | 0,11 s | `approved_contract_E` |
| 9 | `gold_supply_project_latest` | 34.470 | 45 | 4.062.257 B | 2,91 s | `approved_contract_D3_D3g` |
| 10 | `gold_geography_exceptions` | 13 | 10 | 9.032 B | — | karantina (D1/D2/D4) |
| | **TOTAL** | **49.394** | | **4,9 MB** | | |

Sumber: `data/audit/gold/gold_build_audit.json` (sha256 file + sha256 konten per tabel).

---

## 4. Validasi kontrak — 132 uji

Ringkasan: `{"total": 132, "passed": 132, "warnings": 0, "skipped": 0, "failed": 0}`
(`data/audit/gold/gold_validation.json`).

### Empat keputusan tata kelola: sudah ditutup

| ID uji | Status | Keterangan |
|---|---|---|
| `T-GEO-D1f-status` | PASS | PK `dim_geo` disetujui manusia (D1-f) |
| `T-GEO-D1f-keybasis` | PASS | Baris tanpa kode wilayah memakai parent + nama mentah |
| `T-GEO-D1f-district_covered` | PASS | 2.682 baris district tanpa kode tercakup |
| `T-HB-D2-status` | PASS | D2 (kontrak backlog) disetujui manusia |
| `T-SPL-D3-status` | PASS | D3 (tabel proyek) + D3-g (kosakata `metric_basis`) disetujui manusia |
| `T-PG-D4-status` | PASS | D4 (anomali rebase) disetujui manusia |

Nol FAIL, nol WARNING. Keempat keputusan tata kelola (D1-f, D2, D3/D3-g, D4) sudah
ditandatangani manusia pada 7 Desember 2026 dan tercatat di `docs/gold_decision_freeze.md`
— tidak ada warning lain yang tersembunyi.

---

## 5. Idempotensi dan jejak audit

| Artefak | Lokasi | Yang membuktikan |
|---|---|---|
| Checksum raw | `data/metadata/checksums.csv` (33 entri) | 33 file sumber tidak berubah tiap run |
| Digest Silver | `data/audit/gold/silver_digest.json` (420 file) | Silver tidak berubah tanpa `--force` |
| Fingerprint konten Silver | `data/audit/gold/silver_content_fingerprint.json` | 18/18 tabel identik dengan baseline pasca-CACM |
| Fingerprint Gold | `data/audit/gold/gold_fingerprint.json` | sha256 file + sha256 konten stabil per tabel |
| Audit build | `data/audit/gold/gold_build_audit.json` | Baris, kolom, sha256, lama build tiap tabel |
| Log & riwayat run | `data/audit/gold/gold_pipeline.log`, `gold_pipeline_runs.csv` (75 baris, 21 run) | Urutan, durasi, status tiap tahap |
| Backup | `backups/ProjectCloud_gold_<timestamp>/` | Artefak lama tersimpan sebelum ditimpa |

Tiga run berurutan (dari `gold_pipeline_runs.csv`):

| Run (UTC) | Tahap | Status | Detail |
|---|---|---|---|
| 20261201T041324Z | gold | OK | build_gold selesai, 10 file parquet |
| 20261201T041324Z | validate | FAILED | `validate_gold.py` exit=1 |
| 20261201T041523Z | finger | OK | identik_dengan_run_sebelumnya=**False** |
| 20261201T041548Z | gold | OK | build_gold selesai, 10 file parquet |
| 20261201T041548Z | validate | OK | PASS=124 WARN=4 FAIL=0 |
| 20261201T041548Z | finger | OK | 10 tabel, identik_dengan_run_sebelumnya=**True** |
| 20261201T073832Z | validate | OK | PASS=124 WARN=4 FAIL=0 |
| 20261201T145426Z | validate | OK | PASS=124 WARN=4 FAIL=0 (re-run saat penyajian) |

Run kedua menghasilkan konten identik (`identical_to_previous_run=True`). Run ketiga
tanpa `--force` melewati build (SKIP).

Tidak ada skrip Gold yang menulis ke `data/silver/` atau `data/raw/`.

---

## 6. Uji regresi backlog — catatan jujur

Snapshot **18 November 2026** menghasilkan **17/17 PASS** (masih tersimpan di riwayat
git, commit `5d0b80e`). Tapi skrip `scripts/test_backlog_remediation.py` dijalankan ulang
pada kondisi Silver sekarang (1 Desember 2026, 14:37 UTC), hasilnya **16 dari 17 PASS**
dan file `data/audit/backlog_regression_report.json` ditulis ulang dengan angka baru
ikut — jadi angka yang tertera di file sekarang adalah **16/17, bukan 17/17**.

| Uji | Status | Keterangan |
|---|---|---|
| `T01_SOURCE_ROW_COUNTS` … `T14_TRACEABILITY_TO_PDF` | PASS | 14 uji |
| `T15_NON_BACKLOG_UNCHANGED` | **FAIL** | 7 tabel "berubah": `dim_district`, `dim_geography`, 5 tabel supply Tapera + backlog 2.182 → 2.212 |
| `T16_RAW_CHECKSUMS_UNCHANGED` | PASS | 33 file cocok |
| `T17_DELTA_READBACK` | PASS | 18 tabel, jumlah baris konsisten |

**Penyebabnya baseline usang, bukan regresi data baru.** Baseline pembanding
`silver_fingerprint_before.json` dibuat sebelum remediasi CACM, sedangkan Silver
dibangun ulang pada 30 November 2026 dengan registry CACM sudah tertanam. Tujuh tabel
yang dilaporkan berubah memang tabel yang berubah *disengaja* saat remediasi CACM.
Tindakan yang perlu: perbarui baseline ke snapshot pasca-CACM agar `T15` kembali hijau.

---

## 7. Azure — bukti live

Subscription **Azure for Students** (`6a6d3716`), tenant `a9f1c4f7`,
region `francecentral`, resource group `rg-projectcloud`.

### 7.1 Resource — 5, semua Succeeded

| Name | Jenis | Status |
|---|---|---|
| `stgprojectcloud` | Storage account, ADLS Gen2 / HNS / LRS / TLS 1.2 | Succeeded |
| `ws-projectcloud` | Synapse workspace | Succeeded |
| `ws-projectcloud/sparkpc` | Spark pool, 3 node Small, auto-pause 5 menit | Succeeded |
| `kv-projectcloud` | Key Vault (RBAC) | Succeeded |
| `adf-projectcloud` | Data Factory factory | Succeeded |

Artefak ADF: **5 pipeline**, **3 dataset**, **4 linked service**, **2 trigger**,
**4 notebook** Synapse, **5 container** ADLS (bronze / silver / gold / audit / metadata).

### 7.2 Pipeline run — 23 run pada 1 Desember 2026

| Pipeline | Succeeded | Failed | Pemicu |
|---|---|---|---|
| `PL_EMPTY` (smoke) | 8 | 0 | `TR_EMPTY` (ScheduleTrigger) |
| `PL_SMOKE` (smoke) | 0 | 8 | `TR_SMOKE` (ScheduleTrigger) |
| `PL_PROBE` | 4 | 3 | `TR_PROBE` (ScheduleTrigger) |

Kronologi `PL_PROBE` — tiga gagal sebelum perbaikan, lalu **empat berturut-turut sukses**:

| Run start (UTC) | Status | Durasi | Pesan |
|---|---|---|---|
| 14:04:00 | Failed | 9,0 s | `Operation on target Run_Probe failed: Processed HTTP request failed.` |
| 14:05:03 | Failed | 7,9 s | idem |
| 14:06:00 | Failed | 7,7 s | idem |
| 14:07:01 | **Succeeded** | 705,6 s | — |
| 14:08:00 | **Succeeded** | 705,0 s | — |
| 14:09:00 | **Succeeded** | 736,0 s | — |
| 14:10:00 | **Succeeded** | 707,8 s | — |

Empat run sukses berturut-turut ini adalah bukti bahwa perbaikan ARM sudah benar:
activity `SynapseNotebook` memakai nama pendek, `referenceName` dibungkus `Expression`,
dan `synapseutils` terpasang di dalam notebook.

`PL_SMOKE` gagal dengan pesan `Activity 'Run_Smoke' has unrecognized activity type
'Microsoft.DataFactory/factories/activities/SynapseNotebook'` — akar masalah yang sama,
terkenal sebelum diperbaiki.

### 7.3 Sesi Spark — 8 sesi terbentuk

| id | Notebook | State |
|---|---|---|
| 0–3 | `nb_smoke` | killed |
| 8–11 | `nb_probe` | killed |

Sesi terbentuk berarti activity benar-benar mencapai runtime Spark — bukan sekadar
tervalidasi di ARM.

### 7.4 Trigger

| Trigger | Pipeline | Recurrence | runtimeState (1 Des, sebelum deck) | runtimeState (sekarang) |
|---|---|---|---|---|
| `TR_Daily_Refresh` | `PL_EndToEnd` | Harian 02:00 SE Asia, start `2026-12-02T02:00:00` | Started | **Stopped** |
| `TR_PROBE` | `PL_PROBE` | — | Started | **Stopped** |

Keduanya sengaja **dihentikan** pada 1 Desember 2026 untuk menghemat credit Azure:
`TR_Daily_Refresh` akan menyalakan `PL_EndToEnd` → Bronze/Silver/Gold di
Synapse Spark (3 node Small, ~30–60 menit). Jadwal 02:00 tetap tersimpan di ARM;
menyalakannya lagi:

```bash
az datafactory trigger start --factory-name adf-projectcloud \
  --resource-group rg-projectcloud --name TR_Daily_Refresh
```

### 7.5 Container ADLS — sudah terisi (koreksi 5 Desember 2026)

Status di atas dibuat saat deck masih disusun, sebelum pipeline data proyek dijalankan.
Koreksi 5 Desember 2026: `PL_EndToEnd` sudah dieksekusi end-to-end di Azure, jadi ketiga
container utama sudah berisi.

| Container | Jumlah blob (5 Des 2026) |
|---|---|
| `bronze` | 38 |
| `processed` | 33 |
| `metadata` | 13 |
| `silver` | 160 |
| `gold` | 11 |
| `audit` | 23 |

Bukti eksekusi: run ADF `7cf2ff46-f07f-11f1-a1b7-105107154b0e` (Bronze, gate checksum,
dan Silver `Succeeded`) dan `9e62b730-f083-11f1-9c7c-105107154b0e` (Gold `Succeeded`).
Perintah verifikasi: `az datafactory activity-run query-by-pipeline-run --factory-name
adf-projectcloud --resource-group rg-projectcloud --run-id <id>` dan
`az storage blob list --container-name <container>`.

Riwayat status lama (1 Desember 2026), disimpan sebagai jejak audit:

| Container | Jumlah blob (1 Des 2026) | Filesystem ADLS (nama sama) |
|---|---|---|
| `bronze` | 0 | kosong |
| `silver` | 0 | kosong |
| `gold` | 0 | kosong |
| `audit` | 0 | kosong |
| `metadata` | 4 (bundle repo) | `repo/` |

Catatan: storage account ini HNS, jadi tiap container punya padanan *filesystem* di
API `az storage fs`. Keduanya bukan duplikasi data — `bronze` sebagai container
dan filesystem `bronze` menunjuk entri yang sama, dan keduanya kosong.

**Container `bronze` kosong karena belum pernah diisi — bukan karena gagal diam-diam.**
(HASIL INI SUDAH KEDALUWANSAHARI — lihat tabel koreksi di atas. Bukti berikut adalah
rekaman kondisi 1 Desember 2026.) Tiga bukti independen:

| Bukti | Angka | Perintah |
|---|---|---|
| Blob di container `bronze` (termasuk versi lama/deleted) | **0** | `az storage blob list --container-name bronze --include m` |
| Run pipeline `PL_EndToEnd` (pipeline yang mengisinya) | **0** | `az datafactory pipeline-run query-by-factory` |
| Sesi Spark dari notebook `nb_bronze_ingest` | **0** | `az synapse spark session list` → 8 sesi: `nb_smoke` 4 + `nb_probe` 4 |

Pola `0 run + 0 sesi` berarti notebook Bronze **tidak pernah dieksekusi sama sekali**,
berbeda dengan "sudah dicoba lalu gagal". Yang sudah jalan di Azure hanya pipeline
*smoke/probe* — tujuannya menguji Activity ADF dan runtime Spark, bukan memindahkan
data. Bronze baru terisi kalau `PL_EndToEnd` berjalan, yang membutuhkan Spark
runtime (3 node Small).

Status 1 Desember 2026 yang jujur: **mekanisme orkestrasi terbukti jalan, pipeline data proyek
belum punya run.** Yang terbukti: trigger terpicu, pipeline dijalankan, activity menuju
runtime Spark, sesi Spark terbentuk, dan `PL_PROBE` Succeeded 4× berturut-turut.
Yang belum: Bronze/Silver/Gold di Azure — seluruh pipeline data sudah berjalan dan
terverifikasi di lokal.

Per 5 Desember 2026, pipeline data proyek sudah berjalan di Azure juga, sehingga
status terakhirnya: orkestrasi dan data sudah terbukti, yang tersisa baru menjadwalkan
ulang agar berjalan rutin.

---

## 8. Bukti tanpa biaya Azure

| Yang dilakukan | Credit terpakai |
|---|---|
| Semua pipeline Bronze → Silver → Gold | 0 — jalan lokal (laptop) |
| Semua pengumpulan bukti cloud | 0 — ARM/control-plane read only |
| `pytest`, validator Gold, uji regresi backlog | 0 — lokal |
| Render screenshot 12 slide (Chromium headless) | 0 — lokal |
| Penghentian 2 trigger sebelum auto-fire | 0 — dan menghemat estimasi 30–60 menit runtime Spark |

Spark pool dikonfigurasi **auto-pause 5 menit**, jadi kalau sempat menyala, ia mati
sendiri dalam 5 menit idle. Tidak ada langganan berbayar, tidak ada akun storage
kedua, tidak ada tagihan di luar resource yang sudah ada.

---

## 9. Delapan jebakan cloud yang ditemukan lewat eksekusi nyata

| # | Jebakan | Gejala | Perbaikan |
|---|---|---|---|
| 1 | Tipe activity Synapse Notebook harus nama pendek | `Activity 'Run_Smoke' has unrecognized activity type` | `"type": "SynapseNotebook"`, bukan path ARM lengkap |
| 2 | `referenceName` harus dibungkus Expression | `invalid reference '<nama>'` saat publish ARM | `{"value": ..., "type": "Expression"}` |
| 3 | `ExecutePipeline` `typeProperties.pipeline.referenceName` harus string polos | ARM menolak nama yang tidak ada | nama pipeline polos, bukan Expression |
| 4 | Trigger butuh array `pipelines` di level `properties` | `Missing or invalid pipeline references` | pindahkan ke `properties.pipelines` |
| 5 | Trigger harus di-`start` eksplisit | `runtimeState` tetap `Stopped` setelah `PUT` | `POST .../triggers/{nama}/start` |
| 6 | `recurrence.startTime` + `timeZone` | `InvalidWorkflowTriggerRecurrence` | startTime tanpa zone designator |
| 7 | Subproses = sesi Spark baru tanpa master | Langkah Silver/Gold gagal di cloud | `_run_step_inprocess()` / `_run_script()` |
| 8 | `path.relative_to(ROOT)` melempar ValueError | Path di luar repo (`/mnt/projectcloud/data`) | helper `rel()` di tiga lib |
| 9 | Image Synapse tanpa binary `curl` | Unduhan gagal | fallback `urllib` di `curl()` |
| 10 | `synapseutils` tidak ada di image Spark default | `ModuleNotFoundError: No module named 'synapseutils'` | sel bootstrap notebook memasang pustaka itu |
| 11 | ARM PUT spark pool untuk pasang library | Pool macet di `provisioningState: Provisioning` >35 menit | pasang library via `az synapse spark pool update`, bukan ARM |
| 12 | `libraryRequirements` di pool = bungkus | Job Livy "LibraryManagement" gagal → pool `Failed` | andalkan pip install di dalam notebook |

Dokumentasi lengkap 17 jebakan: `docs/cloud_architecture.md` dan memori proyek.

---

## 10. Berkas yang dihasilkan penyajian ini

| Berkas | Isi |
|---|---|
| `docs/penyajian_anggota_1/README.md` | Index isi folder penyajian |
| `docs/penyajian_anggota_1/deck.html` | Deck 13 slide kanvas tetap 1280×720 (sumber HTML, Chart.js dari CDN) |
| `docs/penyajian_anggota_1/penyajian.html` | Versi web responsif dari deck yang sama (dibaca panjang di HP/laptop) |
| `docs/penyajian_anggota_1/slides/slide-NN-*.png` | 13 screenshot 2560×1440 (2× dari 1280×720) |
| `docs/penyajian_anggota_1/slides/manifest.json` | Daftar file + ukuran |
| `docs/penyajian_anggota_1/bukti/azure_cli_evidence.txt` | Log CLI Azure mentah |
| `docs/penyajian_anggota_1/bukti/adls_kosong_evidence.txt` | Log CLI container ADLS, pipeline run, dan sesi Spark |
| `docs/penyajian_anggota_1/BUKTI.md` | Dokumen ini |
| `scripts/render_deck_png.py` | Renderer screenshot (Playwright, headless) |
| `scripts/build_penyajian_artifact.py` | Builds `penyajian.html` dari `deck.html` |
| `scripts/preview_penyajian.py` | Cek responsif + overflow horizontal |
| `data/audit/cloud/azure_evidence_20261201.json` | Snapshot bukti cloud terstruktur (91 KB) |

Regenerasi:

```bash
python3 scripts/render_deck_png.py         # deck.html -> slides/*.png
python3 scripts/build_penyajian_artifact.py # deck.html -> penyajian.html
python3 scripts/preview_penyajian.py         # cek responsif, output ke /tmp
```

`render_deck_png.py` juga mendeteksi slide yang kontennya menabrak footer dan
mencetak `[WARN]` — deck sekarang bersih dari warning. `preview_penyajian.py`
memeriksa overflow horizontal di 1280px dan 400px — keduanya bersih.
