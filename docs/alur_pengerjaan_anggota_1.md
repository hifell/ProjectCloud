# Alur Pengerjaan Anggota 1

> **Bahan mentah untuk diparafrase.** Cakupannya: alur kerja nyata yang
> dikerjakan Anggota 1 (Data Engineering & Cloud Engineer) dalam proyek
> Housing Market Intelligence. Semua angka diverifikasi terhadap repo
> `hifell/ProjectCloud` (commit `27613c6`, 1 Desember 2026) dan subscription
> Azure live (Azure for Students, tenant `a9f1c4f7`, region `francecentral`).

---

## 1. Pembagian Peran

Tiga anggota, batas tanggung jawab tegas agar pekerjaan tidak tumpang tindih.

| Anggota | Jobdesk | Keluaran utama | Bukti serah terima |
|---|---|---|---|
| **Anggota 1** | Data Engineering & Cloud Engineer | Bronze, Silver, Gold, validator, Gold API inti, pipeline cloud, CI/CD | `docs/anggota_2_data_handoff.md`, `docs/anggota_3_ml_handoff.md` |
| **Anggota 2** | Data Analyst & Frontend Developer | Dashboard web 5 modul, analisis deskriptif, integrasi API | `frontend/`, Consumption API |
| **Anggota 3** | Data Scientist & ML/Backend Engineer | Model prediksi IHPR, Prediction API, monitoring, drift | `ml/`, `prediction_api/`, `azure_prediction_api/` |

Batas ditegakkan lewat dua dokumen handoff. Anggota 1 tidak membangun frontend
dan tidak membangun model prediksi; Anggota 2 dan 3 tidak membangun pipeline dan
tidak menyentuh Silver maupun Gold.

---

## 2. Urutan Pengerjaan

Dua belas tahap, dari pemetaan sumber sampai integrasi dan gerbang otomatis.

| # | Tahap | Yang dikerjakan | Hasil terverifikasi |
|---|---|---|---|
| 1 | Pemetaan sumber | `scripts/discover_sources.py`; tiap entri dicatat di `docs/Source_Registry.md` lengkap dengan lisensi, periode, format, dan status `VERIFIED`/`UNVERIFIED` | 33 entri terregistrasi; 2 berstatus `UNVERIFIED` (hak redistribusi SHPR, Web API BPS) |
| 2 | Akuisisi & Bronze | `scripts/download_datasets.py` + `scripts/_bps_acquire.py` (token BPS session-scoped, cookie wajib, token tidak pernah disimpan) | 33 file, 167 MB, manifest `checksums.csv` 33 entri sebagai gerbang |
| 3 | Silver | `scripts/run_silver_pipeline.py` — 8 langkah berurutan; rekonsiliasi geografi via Code-Anchored Candidate Matching (CACM) | 18 tabel Delta, 348.117 baris |
| 4 | Review & remediasi Silver | Audit pra-build → 4 bug transformasi diperbaiki; 3 keputusan manusia diambil: GABUNGAN 18 KOTA sebagai agregat bukan kota, tingkat nasional `'99'`, karantina backlog tidak dipaksa terpetakan; remediasi kedua menaikkan backlog 2.182 → 2.212 | 17/17 uji regresi PASS (`data/audit/backlog_regression_report.json`, snapshot 18 November 2026) |
| 5 | Desain & keputusan Gold | Kontrak ditulis **sebelum** tabel dibangun: `docs/gold_data_contracts.md`, `gold_join_matrix.md`, `gold_quality_rules.md`; 4 keputusan berdampak skema (D1-f, D2, D3/D3-g, D4) dibawa ke review manusia lalu dibekukan di `docs/gold_decision_freeze.md` | Kontrak + validator otomatis; keputusan belum ditandatangani **tidak ditebak** — tabel ditandai `decision_status` |
| 6 | Build & validasi Gold | `scripts/_gold_build.py` + `scripts/build_gold.py`; `scripts/validate_gold.py` menjalankan 128 uji kontrak | 10 tabel Parquet, 49.394 baris; **124 PASS / 4 WARNING / 0 FAIL** |
| 7 | Bukti idempotensi | 3 run berurutan (G rebuild, H rebuild, I tanpa `----force`); Silver 18/18 identik dengan baseline pasca-CACM; checksum 33 file raw tiap run | G dan H konten identik (`identical_to_previous_run=True`); I melewati build (SKIP) |
| 8 | Pipeline lokal & API | `scripts/run_gold_pipeline.py` (5 tahap: raw/silver/gold/validate/finger, log per tahap, exit code, backup otomatis); `scripts/gold_api.py` dengan inti portabel `route(method, path, params)` | Backup ke `backups/ProjectCloud_gold_<ts>/`; 14 rute read-only, selftest 14/14 OK |
| 9 | Serah terima | `docs/anggota_2_data_handoff.md` (kontrak akses 10 tabel, join anti-fanout, contoh query, batas agregasi); `docs/anggota_3_ml_handoff.md` (kontrak fitur/target + 6 jebakan filter wajib) | Dua dokumen handoff; sekaligus mendokumentasikan bug pandas `merge` yang mencocokkan NULL dengan NULL → fan-out |
| 10 | Port ke cloud Azure | Prinsip **port, bukan tulis ulang**: script Python sama, lokasi folder data berubah lewat `PROJECTCLOUD_DATA_ROOT` | 6 jebakan teknis teridentifikasi dan ditangani di `scripts/`, bukan di notebook |
| 11 | Provisioning & orkestrasi | `scripts/provision_cloud.py` idempoten, 10 langkah resource; deploy artefak ADF berurutan: linked service → dataset → pipeline → trigger | 5 resource Azure, 5 container, 4 linked service, 4 pipeline proyek, 3 dataset, 1 trigger, 4 notebook |
| 12 | Integrasi & CI/CD | `.github/workflows/ci.yml` 2 job (pytest + validator Gold), `concurrency` batalkan run lama; integrasi 3 layanan diuji live sebelum merge | 45 fungsi uji di `tests/`; gate otomatis pada setiap push/PR ke `main` |

---

## 3. Detail Tahap Kunci

### Tahap 3 — Silver

Delapan langkah: `build_geography_master` → `audit_shpr` → `map_tapera_geography`
→ `analyze_tapera_semantics` → `build_silver_bi` → `build_silver_bps` →
`build_silver_tapera` → `validate_silver`.

Bagian tersulit Silver adalah rekonsiliasi geografi. Nama wilayah di BI, BPS,
dan Tapera tidak sama, dan kode administrasi BPS tidak dipakai semua lembaga.
Solusinya CACM: kode wilayah hanya diambil dari registry master, pencocokan nama
berurutan ketat → longgar → prefiks, status `matched` hanya bila confidence 1,0.
Registry mencatat `match_confidence` (1,0 / 0,95 / 0,0) dan `validation_status`
(matched / ambiguous / ambiguous_truncated_name). Setiap kegagalan tidak
dibuang, melainkan dikarantina ke `gold_geography_exceptions` (13 baris).

### Tahap 5 — Keputusan yang belum ditandatangani

| ID | Isu | Efek ke data | Status |
|---|---|---|---|
| D1-f | Primary key final `dim_geo` | Grain terbukti-unik (berkode → level+kode; tanpa kode → parent+nama mentah), 91 grup duplikat dihindari | `provisional_pending_D1f` |
| D2 | Kontrak backlog (`geography_status`, `coverage_denominator`, `coverage_note`) | Tidak mengubah data | `provisional_pending_D2` |
| D3 / D3-g | Tabel proyek supply + kosakata `metric_basis` | Tidak mengubah data | `provisional_pending_D3_D3g` |
| D4 | Aturan anomali rebase 2002–2018 | 16 baris Samarinda ditandai eksplisit, `is_forecasting_eligible=False` | `provisional_pending_D4` |

Empat WARNING pada validator persis mencerminkan keempat keputusan ini. Kalau
keputusan ditutup, cukup ubah `scripts/_gold_build.py` lalu
`python3 scripts/run_gold_pipeline.py --force` — Silver tidak perlu dibangun ulang.

### Tahap 10 — Enam jebakan teknis cloud

| Jebakan | Gejala | Perbaikan di mana |
|---|---|---|
| Subproses = sesi Spark baru tanpa master | Langkah Silver/Gold gagal di cloud | `_run_step_inprocess()` dan `_run_script()` — jalan in-process |
| `path.relative_to(ROOT)` melempar ValueError | Path di luar repo (`/mnt/projectcloud/data`) | Helper `rel()` di `_pipeline_lib.py`, `_silver_lib.py`, `_gold_lib.py` |
| Image Synapse tanpa binary `curl` | Unduhan gagal | Fallback `urllib` di `curl()` |
| Tipe activity Synapse Notebook harus nama pendek | `Activity 'Run_Smoke' has unrecognized activity type` | `"type": "SynapseNotebook"`, bukan path ARM lengkap |
| `referenceName` harus dibungkus Expression | `invalid reference '<nama>'` saat publish ARM | `{"value": ..., "type": "Expression"}` |
| `synapseutils` tidak ada di image Spark default | `ModuleNotFoundError: No module named 'synapseutils'` | Sel bootstrap notebook memasang pustaka itu |

### Tahap 11 — Provisioning

`scripts/provision_cloud.py` idempoten: setiap langkah dicek dulu, jadi aman
dijalankan ulang. Sepuluh langkah: resource group, storage account, container,
Synapse workspace, spark pool, Key Vault, role assignment, secret, ADF factory,
deploy artefak ADF.

Peran diberikan **per container**, bukan di seluruh subscription: Contributor
biasa tidak cukup karena Spark/Synapse menulis Delta dan Parquet butuh izin
*data plane*. Secrets hanya di Key Vault; password SQL admin Synapse hanya di
`/tmp/synapse_sql_pw.txt` — tidak pernah masuk repo.

---

## 4. Status Eksekusi Cloud

Angka di bagian ini diverifikasi ulang pada **5 Desember 2026** lewat `az`
CLI read-only; snapshotnya tersimpan di
`data/audit/cloud/azure_evidence_20261205.json` (snapshot sebelumnya:
`data/audit/cloud/azure_evidence_20261201.json`).

**Sudah terbukti berjalan — pipeline data proyek, bukan hanya mekanisme.**
Pada 2026-12-05 pipeline `PL_EndToEnd` menjalankan Bronze, gate checksum, dan
Silver sampai `Succeeded` (run `7cf2ff46-f07f-11f1-a1b7-105107154b0e`), lalu
tahap Gold `Succeeded` pada run `9e62b730-f083-11f1-9c7c-105107154b0e`.
Isi ADLS sekarang: bronze 38 blob, processed 33, metadata 13, silver 160,
gold 11, audit 23.

Riwayat 23 pipeline run pada 1 Desember 2026 (mekanisme orkestrasi):

| Pipeline | Run | Status | Bukti |
|---|---|---|---|
| `PL_EMPTY` (smoke) | 8 | **Succeeded** | Pipeline kosong dipicu `ScheduleTrigger`, selesai normal |
| `PL_SMOKE` (smoke) | 8 | **Failed** | Activity `SynapseNotebook` masuk ke runtime Spark, 4 sesi `nb_smoke_sparkpc_*` terbentuk, gagal karena `synapseutils` tidak ada di image default |
| `PL_PROBE` (verifikasi perbaikan) | 3 **Failed** → 4 **Succeeded** | **Succeeded** | 3 run pertama gagal `Processed HTTP request failed`; setelah perbaikan ARM, 4 run berturut-turut sukses (705–736 detik) — activity `SynapseNotebook` terbukti jalan sampai selesai |

Delapan sesi Spark terbentuk: 4 `nb_smoke` + 4 `nb_probe`. Trigger terpicu,
pipeline dijalankan, activity menuju runtime Spark, dan `PL_PROBE` **Succeeded
4× berturut-turut** — akar masalah `type` activity dan `referenceName` sudah
terbatas benar oleh eksekusi nyata, bukan hanya klaim.

**Tiga jebakan cloud yang baru ditemukan 5 Desember 2026.** Semuanya sudah
diperbaiki dan tercatat di `docs/cloud_architecture.md`: `synapseutils` tidak
pernah ada di PyPI publik sehingga container tidak bisa di-mount (file
disalin lewat Hadoop FileSystem API), `SPARK_HOME`/`fs.defaultFS` bawaan node
Synapse membuat file hasil tulis mendarat di ADLS, dan pandas di node lebih
lama sehingga `groupby.apply(include_groups=...)` ditolak.

**Trigger harian tetap dihentikan.** `TR_Daily_Refresh` ber-`runtimeState:
Stopped` (dicek ulang 2026-12-05). Alasannya economics: jadwal
`TR_Daily_Refresh` (harian 02:00 SE Asia) akan menyalakan
`PL_EndToEnd` → Bronze/Silver/Gold di Synapse Spark, yaitu 3 node
Small selama ~30–60 menit setiap hari, dan jadwal itu belum disetujui.
Jadwal tetap tersimpan di ARM, jadi bisa dinyalakan lagi kapan saja:

```bash
az datafactory trigger start --factory-name adf-projectcloud \
  --resource-group rg-projectcloud --name TR_Daily_Refresh
```

Di sisi lokal, pipeline Bronze → Silver → Gold **berjalan dan terverifikasi**:
10 tabel Gold, 49.394 baris, validator 124 PASS / 4 WARNING / 0 FAIL.

---

## 5. Batas Pengerjaan Anggota 1

| Yang sengaja tidak dikerjakan | Diteruskan ke | Cara penerusan |
|---|---|---|
| Frontend dan dashboard | Anggota 2 | API Gold inti portabel (`route()`), handoff kontrak akses 10 tabel |
| Model prediksi, evaluasi, drift, retraining | Anggota 3 | Kontrak fitur, target, 6 jebakan filter wajib |
| Deployment komponen non-pipeline di cloud | Anggota 2/3 | `route()` dipetakan ke Azure Functions. Per 2026-12-05, deploy dikerjakan bersama: satu Function App `func-ihmi` melayani dashboard, API Gold, dan API Prediksi dari satu origin (`https://func-ihmi.azurewebsites.net/`), detail di `docs/cloud_architecture.md` §8 |

---

## 6. Bukti Integritas

| Artefak | Lokasi | Yang membuktikan |
|---|---|---|
| Checksum raw | `data/metadata/checksums.csv` (33 entri) | 33 file sumber tidak berubah tiap run |
| Digest Silver | `data/audit/gold/silver_digest.json` (420 file) | Silver tidak berubah tanpa `--force` |
| Fingerprint konten Silver | `data/audit/gold/silver_content_fingerprint.json` | 18/18 tabel identik dengan baseline pasca-CACM |
| Fingerprint Gold | `data/audit/gold/gold_fingerprint.json` | sha256 file + sha256 konten stabil per tabel |
| Audit build | `data/audit/gold/gold_build_audit.json` | Baris, kolom, sha256, lama build tiap tabel |
| Log & riwayat run | `data/audit/gold/gold_pipeline.log`, `gold_pipeline_runs.csv` | Urutan, durasi, status tiap tahap |
| Validasi kontrak | `data/audit/gold/gold_validation.json` | 128 uji: 124 PASS / 4 WARNING / 0 FAIL |
| Backup | `backups/ProjectCloud_gold_<timestamp>/` | Artefak lama tersimpan sebelum ditimpa |
| Regresi backlog | `data/audit/backlog_regression_report.json` | 17/17 PASS pada snapshot 18 November 2026, golden values tercatat |
| Handoff | `docs/anggota_2_data_handoff.md`, `docs/anggota_3_ml_handoff.md` | Kontrak serah terima ke dua anggota lain |
| Pemeriksaan pra-freeze | `docs/gold_pre_freeze_audit.md` | Cacat skema dan data yang tertangkap sebelum freeze |

Tidak ada skrip Gold yang menulis ke `data/silver/` atau `data/raw/`. Build
Silver punya entry point terpisah dan tidak dipanggil pipeline Gold.

**Catatan tentang uji regresi.** Angka 17/17 PASS di atas adalah snapshot
remediasi 18 November 2026, ketika hanya tabel backlog yang berubah dan
baseline pembanding `silver_fingerprint_before.json` masih berlaku. Kalau skrip
`scripts/test_backlog_remediation.py` dijalankan ulang pada kondisi Silver
saat ini, hasilnya **16 dari 17 PASS** — dan file
`data/audit/backlog_regression_report.json` ditulis ulang dengan angka baru
ikut, sehingga file tersebut sekarang berisi **16/17, bukan 17/17**.
Uji `T15_NON_BACKLOG_UNCHANGED` gagal karena baseline pembanding dibuat
sebelum remediasi CACM, sedangkan Silver kembali dibangun pada 30 November 2026
dengan registry CACM sudah tertanam. Tujuh tabel yang dilaporkan "berubah"
adalah tabel yang memang berubah disengaja pada remediasi CACM (`dim_district`,
`dim_geography`, dan lima tabel supply Tapera) plus tabel backlog. Uji lain —
termasuk `T16_RAW_CHECKSUMS_UNCHANGED` (33 file cocok) dan `T17_DELTA_READBACK` —
tetap lulus. Dengan kata lain, kegagalan itu akibat baseline yang usang, bukan
regresi data baru. Baseline pembanding perlu diperbarui ke snapshot pasca-CACM
agar uji ini kembali hijau.

---

## 7. Ukuran Pengeluaran Kerja

| Aspek | Nilai |
|---|---|
| Skrip Python | 50 file, 14.874 baris di `scripts/` |
| Dokumen | 44 file `.md` di `docs/` — 35 file inti (termasuk 2 baru di `docs/penyajian_anggota_1/`), 8 di `docs/anggota_2/`, dan `docs/anggota_2_data_handoff.md` |
| Artefak audit | `data/audit/` — log, run csv, fingerprint, validation json, build audit, digest Silver, laporan regresi |
| Tabel dihasilkan | 10 Gold (Parquet) + 18 Silver (Delta) |
| Uji kontrak | 128 uji T-*, plus 17 uji regresi backlog, plus 45 fungsi uji pytest |
| Resource Azure | 5 resource, 5 container, 4 linked service, 5 pipeline, 3 dataset, 2 trigger, 4 notebook, 1 spark pool, 1 Key Vault |

---

## 8. Sumber Verifikasi

| Data | Sumber |
|---|---|
| Registri 33 entri + status lisensi | `docs/Source_Registry.md` |
| Manifest checksum 33 entri | `data/metadata/checksums.csv` |
| 8 langkah Silver, 18 tabel | `scripts/run_silver_pipeline.py` (`STEPS`, `SILVER_TABLES`) |
| Baris Silver per tabel | `_delta_log` versi terakhir tiap tabel + parquet part |
| 10 tabel Gold + builder + urutan | `scripts/build_gold.py` (`TABLES`, `STAGE_TABLES`) |
| Baris, kolom, byte, lama build | `data/audit/gold/gold_build_audit.json` |
| 128 uji, 124/4/0 | `data/audit/gold/gold_validation.json` |
| 17 uji regresi | `data/audit/backlog_regression_report.json` |
| 5 tahap pipeline | `scripts/run_gold_pipeline.py` (`STAGES`) |
| Backup path | `scripts/run_gold_pipeline.py` (`BACKUP_ROOT`) |
| 14 rute API | `scripts/gold_api.py`; `--selftest` → 14/14 OK |
| 10 langkah provisioning | `scripts/provision_cloud.py` (`main`) |
| 6 jebakan cloud | `scripts/_cloud_lib.py`, `scripts/_pipeline_lib.py`, `adf/pipeline/`, `synapse/notebooks/` |
| CI/CD | `.github/workflows/ci.yml` |
| Handoff antar anggota | `docs/anggota_2_data_handoff.md`, `docs/anggota_3_ml_handoff.md` |
| 23 pipeline run | `az datafactory pipeline-run query-by-factory --resource-group rg-projectcloud` |
| Trigger berhenti | ARM `GET` trigger → `runtimeState: Stopped`, `startTime: 2026-12-02T02:00:00` tersimpan |
| 8 sesi Spark | `az synapse spark session list --spark-pool-name sparkpc` → 4 `nb_smoke` + 4 `nb_probe` |
| Isi ADLS | `az storage blob list` → bronze 38, processed 33, metadata 13, silver 160, gold 11, audit 23 blob |
| 5 resource Azure | `az resource list --resource-group rg-projectcloud` |
| Git history 12 tahap | `git log --date=short` repo `hifell/ProjectCloud` |
| Snapshot bukti cloud | `data/audit/cloud/azure_evidence_20261205.json` |
| Penyajian hasil | `docs/penyajian_anggota_1/` — deck 12 slide, `BUKTI.md`, 12 PNG |