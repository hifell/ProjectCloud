# Panduan Pipeline Data Lokal (Raw → Bronze → Silver → Gold → Parquet)

Dokumen ini adalah rujukan operasional untuk Person 1 (Data Engineering).
Semua berjalan **lokal** (Linux + Python + PySpark + Delta Lake). Tidak ada
Azure, ADLS Gen2, Data Factory, atau Functions yang dipakai - lihat
[Bagian Defer](#9-item-yang-didefer-ke-cloud).

---

## 1. Kebutuhan lingkungan

| Komponen | Versi | Lokasi |
|---|---|---|
| Python | 3.12.7 | sistem |
| PySpark | 3.4.4 | pip |
| delta-core_2.12 | 2.4.0 | `libs/delta-core_2.12-2.4.0.jar` |
| delta-storage | 2.4.0 | `libs/delta-storage-2.4.0.jar` |
| JDK | Temurin **17** (wajib) | `tools/jdk-17.0.21+9` |

> JDK 21 sistem **tidak kompatibel** dengan Spark 3.4 (`DirectByteBuffer(long,int)`
> dihapus di JDK 21). Semua skrip memakai `spark_session()` dari
> `scripts/_silver_lib.py`, yang mem-pinned `JAVA_HOME` ke JDK 17 proyek.
> Jangan mengimpor pyspark langsung di skrip baru tanpa helper itu.

---

## 2. Peta folder

```
data/
  raw/          # 33 file sumber (checksummed, TIDAK PERNAH diubah)
  processed/    # Bronze: hasil parsing per sumber
  silver/       # Silver v3: 18 Delta table (12 fact + 6 dimensi)
    bank_indonesia/ bps/ bp_tapera/ dimensions/
  gold/         # GOLD: Parquet (output resmi)
    parquet/<tabel>.parquet
  audit/        # log, fingerprint, laporan validasi
    gold/gold_pipeline.log
    gold/gold_pipeline_runs.csv
    gold/gold_fingerprint.json
    gold/gold_validation.json
    gold/gold_build_audit.json
    gold/silver_digest.json
  metadata/checksums.csv   # manifest checksum raw
backups/   # backup artefak Gold (lokasi bisa diatur lewat PROJECTCLOUD_BACKUP_ROOT)   # backup artefak Gold & Silver
```

---

## 3. Entry point

```bash
cd <path-repo-ini>

# Semua tahap: raw -> silver -> gold -> validate -> finger
python3 scripts/run_gold_pipeline.py

# Tahap tertentu
python3 scripts/run_gold_pipeline.py --stages gold validate
python3 scripts/run_gold_pipeline.py --stages finger

# Paksa build ulang Gold walau Silver tidak berubah
python3 scripts/run_gold_pipeline.py --force
```

Exit code: `0` sukses, `1` ada tahap gagal, `2` salah pakai argumen.

### Tahap dan prasyarat

| # | Tahap | Apa yang dilakukan | Prasyarat |
|---|---|---|---|
| 1 | `raw` | Verifikasi checksum 33 file raw vs `data/metadata/checksums.csv` | manifest ada |
| 2 | `silver` | Hitung digest file `data/silver/` (sha256 per file, Delta + mirror CSV) dan deteksi file yang berubah. Tanpa Spark - ringan, aman dijalankan sering | tanpa Spark |
| 3 | `gold` | Backup artefak Gold lama, lalu build 10 tabel Gold ke Parquet | tahap `silver` OK |
| 4 | `validate` | Jalankan validator kontrak Gold (127 uji T-*) | Parquet Gold ada |
| 5 | `finger` | Fingerprint sha256 tiap file Parquet + sha256 konten stabil, bandingkan dengan run sebelumnya | tahap `gold` OK |

**Tidak ada tahap yang membangun ulang Silver.** Silver punya entry point
sendiri (`scripts/run_silver_pipeline.py`) dan **dilarang** memakai flag
`--clean`. Pipeline Gold hanya membaca Silver.

### Aturan idempotensi

- Tahap `gold` **dilewati** bila digest Silver tidak berubah sejak run
  sebelumnya **dan** artefak Gold sudah ada. Gunakan `--force` untuk rebuild.
- Tahap `silver` menulis `silver_digest.json` (sha256 per file Silver); file yang berubah dicatat di
  `changed_since_previous`.
- Tahap `finger` membandingkan **sha256 konten stabil** tiap tabel dengan run
  sebelumnya. Kolom waktu build (`exception_detected_at_utc`) dikecualikan dari
  konten stabil, jadi dua build tetap dianggap identik walau jam eksekusi beda.
  dan menulis `identical_to_previous_run`.

### Backup & pemulihan

Sebelum Gold ditimpa, artefak lama dicadangkan ke:

```
backups/ProjectCloud_gold_<YYYYMMDD_HHMMSS>/
    parquet/            # salinan file Parquet Gold
    gold_fingerprint.json
    gold_validation.json
    gold_build_audit.json
```

Pemulihan manual:

```bash
cp backups/ProjectCloud_gold_<ts>/parquet/*.parquet data/gold/parquet/
```

Backup **tidak pernah dihapus** oleh pipeline.

---

## 4. Build per tabel (tanpa pipeline penuh)

```bash
python3 scripts/build_gold.py --all
python3 scripts/build_gold.py --stage dimensions   # dim_geo, dim_wilayah_successor, dim_period
python3 scripts/build_gold.py --stage price        # gold_price_index, gold_price_growth
python3 scripts/build_gold.py --stage bps          # backlog, condition, socioeconomic
python3 scripts/build_gold.py --stage supply       # gold_supply_project_latest
python3 scripts/build_gold.py --tables dim_geo dim_period
```

Validator dan generator kamus data:

```bash
python3 scripts/validate_gold.py                    # regresi kontrak Gold
python3 scripts/generate_gold_data_dictionary.py    # regenerate docs/gold_final_data_dictionary.md
```

---

## 5. API lokal untuk Anggota 2

```bash
python3 scripts/gold_api.py --selftest              # uji rute (tanpa server)
python3 scripts/gold_api.py --serve --port 8080     # http://127.0.0.1:8080
```

Rute tersedia: `/health`, `/tables`, `/price-index`, `/price-growth`,
`/price-trend`, `/city-comparison`, `/backlog`, `/housing-condition`,
`/socioeconomic`, `/supply`, `/geo`, `/periods`, `/exceptions`.

Inti API adalah fungsi `route(method, path, params) -> (status, payload)` di
`scripts/gold_api.py`. Fungsi inilah yang dipindahkan ke Azure Functions nanti
(satu rute = satu function) tanpa mengubah frontend.

---

## 6. Contoh query langsung ke Parquet

```python
import pandas as pd
P = "data/gold/parquet/"

idx = pd.read_parquet(P + "gold_price_index.parquet")
idx[(idx.area == "BANDUNG") & (idx.building_type == "TOTAL")
    & (idx.vintage == "2026Q3")][["period", "index_value"]].sort_values("period")

bl = pd.read_parquet(P + "gold_housing_backlog.parquet")
bl[(bl.geography_level == "regency") & (bl.backlog_type == "backlog_1")
    & (bl.observation_year == 2026)][["geography_name", "backlog_pct"]]
```

```bash
# CLI cepat tanpa Spark
python3 - <<'PY'
import pandas as pd
df = pd.read_parquet("data/gold/parquet/gold_price_index.parquet")
print(df[df.area == "BANDUNG"].head())
PY
```

---

## 7. Troubleshooting

| Gejala | Penyebab | Tindakan |
|---|---|---|
| `DirectByteBuffer(long,int)` | JDK 21 dipakai | Pastikan lewat `spark_session()` (`_silver_lib.py`) |
| `Delta jars missing` | jar tidak ada di `libs/` | Cek `ls libs/` |
| `FAIL: tabel tidak ada` | Gold belum di-build | Jalankan `build_gold.py --all` |
| `himpunan wilayah kedua tipe identik` gagal | Silver berubah | Jalankan tahap `silver` lalu `gold --force` |
| Memory habis | Spark + pandas bersamaan | Jalankan tahap terpisah; `local[2]`, `driver.memory 1500m` |

---

## 8. Jejak audit

| File | Isi |
|---|---|
| `data/audit/gold/gold_pipeline.log` | log semua tahap (timestamp, status, durasi) |
| `data/audit/gold/gold_pipeline_runs.csv` | satu baris per tahap per run |
| `data/audit/gold/gold_build_audit.json` | jumlah baris/kolom/file + sha256 per tabel |
| `data/audit/gold/gold_validation.json` | hasil 127 uji kontrak |
| `data/audit/gold/gold_fingerprint.json` | sha256 file Parquet + sha256 konten stabil + tanda identik/tidak |
| `data/audit/gold/silver_digest.json` | digest file `data/silver/` (sha256 per file) |
| `data/audit/gold/silver_content_fingerprint.json` | digest isi 18 tabel Silver (metode `silver_fingerprint.py`, banding baseline pasca-CACM) |

---

## 9. Item yang didefer ke cloud

Tidak dikerjakan sekarang (bukan kegagalan): Azure Data Factory, ADLS Gen2,
Azure Functions, Azure SQL, deployment cloud, autentikasi API, dan
scheduling. Semua keputusan desain dibuat supaya migrasi itu hanya menyentuh
lapisan orkestrasi dan penyimpanan, bukan logika bisnis.
