# Kebijakan Distribusi Data - ProjectCloud

Status: disusun 2026-11-19, sudah diverifikasi terhadap sumber resmi.
Repository: **Private** - hanya collaborator yang ditambahkan yang bisa melihat.

## Ringkasan

| Sumber | Tabel Gold turunan | Lisensi / dasar distribusi | Status di repo |
|---|---|---|---|
| BP Tapera (SUP-001 s.d. 007) | `gold_supply_project_latest`, sebagian `dim_geo` (district), `dim_period` | **CC-BY-4.0** (Visibilitas Publik, akses file terbuka di `opendata.tapera.go.id`) | **Termasuk** |
| BPS (StatPer 2026, IHPP 2025) | `gold_housing_backlog`, `gold_housing_condition`, `gold_socioeconomic` | Ketentuan Penggunaan BPS: konten gratis & non-eksklusif, penggunaan data komersial/nonkomersial diizinkan, **penyalinan & distribusi diizinkan, atribusi wajib** | **Termasuk** |
| Bank Indonesia (SHPR / IHPR Primer) | `gold_price_index`, `gold_price_growth` | Halaman publikasi hanya memuat "©2026 Bank Indonesia"; **tidak ada lisensi data terbuka atau pernyataan hak redistribusi**. Pada `docs/Source_Registry.md` status hak redistribusi dicatat UNVERIFIED | **TIDAK termasuk** - distribusi lewat jalur terpisah |

## Tabel Gold yang tidak di-commit

`data/gold/parquet/gold_price_index.parquet` dan
`data/gold/parquet/gold_price_growth.parquet` tidak masuk Git karena hak
redistribusi turunan SHPR belum terverifikasi. Tidak ada data Gold yang diubah
untuk keperluan upload - file di mesin lokal tetap utuh.

### Cara memperoleh kedua tabel tersebut (pilih salah satu)

1. **Transfer terpisah dari Anggota 1** (paling cepat). Anggota 1 menyalin dua
   file itu ke kanal privat (mis. pesan)|drive tim), lalu Anggota 2 menaruhnya di
   `data/gold/parquet/` dengan nama file yang sama. Skema/kolom tetap identik
   dengan yang lain - tidak perlu rebuild.
2. **Ambil ulang dari sumber publik BI**, lalu bangun ulang:
   - Unduh data series SHPR triwulan terbaru dari halaman publikasi BI
     (URL tercatat di `data/metadata/source_registry.csv`).
   - Jalankan pipeline Silver (`scripts/run_silver_pipeline.py`) lalu Gold
     (`scripts/run_gold_pipeline.py --force`) di mesin sendiri.
   - Jalankan pipeline Silver butuh JDK 17 + jar Delta di `libs/`
     (lihat `docs/local_pipeline_guide.md`).

Metadata kedua tabel (skema, jumlah baris, definisi kolom, contoh nilai) sudah
tersedia di `docs/gold_final_data_dictionary.md`, sehingga kerangka analisis bisa
dimulai sebelum file-nya tersedia.

Setelah dua file itu ada di `data/gold/parquet/`:
- `python3 scripts/gold_api.py --selftest` -> 14/14 OK (seluruh endpoint aktif)
- `python3 scripts/validate_gold.py` -> 124 PASS / 4 WARNING / 0 FAIL

Sebelum dua file itu tersedia:
- selftest tetap 14/14 OK; endpoint harga membalas HTTP 503
  (`table_not_available_in_repo`)
- validator -> 97 PASS / 3 WARNING / 2 SKIPPED / 0 FAIL

Status repository: **Private** (bukan Public). Jika pemilik memutuskan dua tabel BI
boleh masuk repo (repo private, collaborator terbatas), cukup hapus aturan
`.gitignore` untuk kedua file itu lalu `git add -f` keduanya.

Artefak audit turunan BI yang juga tidak di-commit:
`data/audit/gold_pre_freeze_audit/bi_growth_recomputed.csv` (4.105 baris nilai
pertumbuhan hasil rekomputasi dari indeks SHPR). Artefak audit lain di repo
hanya berisi metadata struktural (jumlah baris, ambang, status) - bukan nilai
data mentah.

## Aturan atribusi

- BPS: "Sumber: Badan Pusat Statistik (BPS), [judul publikasi], [tahun]" +
  tautan ke publikasi.
- BP Tapera: "Sumber: BP Tapera, Data Supply Perumahan (SUP-001 s.d. SUP-007),
  [tahun], lisensi CC-BY-4.0".
- Bank Indonesia: "Sumber: Bank Indonesia, Survei Harga Properti Residensial
  (SHPR), triwulan [..]".

## Larangan

- Tidak mengunggah ulang data BPS/Tapera ke repository publik.
- Tidak mempublikasikan turunan SHPR sebelum ada dasar lisensi yang jelas.
- Tidak boleh mengklaim stok rumah, keterjangkauan, atau return investasi yang
  tidak didukung data (lihat `docs/anggota_2_data_handoff.md`).
