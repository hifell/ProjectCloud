# Penyajian Hasil — Anggota 1

Data Engineering & Cloud Engineer · Housing Market Intelligence · 1 Desember 2026.

## Isi folder

| Berkas | Isi | Untuk apa |
|---|---|---|
| **`BUKTI.md`** | Dokumen bukti lengkap — semua angka + file sumber + perintah verifikasi | Dokumen utama, ditempel ke laporan atauMahasiswa/dosen |
| `slides/slide-*.png` | 13 screenshot 2560×1440 (2× dari 1280×720) | Ditempel ke Word / PowerPoint |
| `deck.html` | Deck kanvas tetap 1280×720 (13 slide, Chart.js) | Sumber render PNG; bisa dibuka di browser |
| `penyajian.html` | Versi web responsif dari deck yang sama | Dibaca panjang di layar HP/laptop |
| `bukti/azure_cli_evidence.txt` | Log CLI Azure mentah | Lampiran bukti |
| `bukti/adls_kosong_evidence.txt` | Log CLI container ADLS + pipeline run + sesi Spark | Lampiran bukti status container (snapshot lama, sebelum pipeline berjalan) |
| `slides/manifest.json` | Daftar file screenshot + ukuran | Inventaris |

## Slide

| # | Judul | Isi |
|---|---|---|
| 01 | Judul | Ringkasan 5 angka utama |
| 02 | Peran anggota | Batas tanggung jawab 3 anggota |
| 03 | Alur 12 tahap | Peta kerja, Bronze sampai CI/CD |
| 04 | Silver | 18 tabel, 348.117 baris, rekonsiliasi geografi CACM |
| 05 | Gold | 10 tabel, 49.394 baris, status keputusan tiap tabel |
| 06 | Validasi kontrak | 132 uji: 132 PASS / 0 WARNING / 0 FAIL |
| 07 | Idempotensi | 3 run berurutan, jejak audit |
| 08 | Azure live | 5 resource, 23 pipeline run |
| 08b | Container ADLS kosong | Snapshot lama: kenapa bronze kosong pada 1 Desember 2026, sebelum pipeline berhasil |
| 09 | Jebakan teknis | 8 jebakan cloud + perbaikannya |
| 10 | Efisiensi biaya | Bukti diambil tanpa menyalakan Spark |
| 11 | Serah terima | Handoff ke Anggota 2 & 3 |
| 12 | Ringkasan | Yang terbukti vs yang masih terbuka |

## Regenerasi

```bash
python3 scripts/render_deck_png.py        # deck.html -> slides/*.png
python3 scripts/build_penyajian_artifact.py # deck.html -> penyajian.html (responsif)
python3 scripts/preview_penyajian.py        # cek responsif + overflow, output ke /tmp
```

`render_deck_png.py` mendeteksi slide yang kontennya menabrak footer dan mencetak
`[WARN]`. Deck sekarang bersih dari warning.

## Ringkasan bukti

- **348.117 baris** Silver di 18 tabel Delta · **49.394 baris** Gold di 10 tabel Parquet
- **132 uji kontrak: 132 PASS / 0 WARNING / 0 FAIL** — 4 keputusan tata kelola (D1-f, D2, D3/D3-g, D4) sudah ditandatangani manusia pada 7 Desember 2026
- **69 pytest passed**, CI gate otomatis di setiap push/PR ke `main`
- **Azure live**: 5 resource Succeeded, 23 pipeline run, 8 sesi Spark, `PL_PROBE` Succeeded 4× berturut-turut
- **Pipeline Azure sudah jalan (5 Desember 2026)** — Bronze, gate checksum, dan Silver `Succeeded` pada run `7cf2ff46-f07f-11f1-a1b7-105107154b0e`; Gold `Succeeded` pada run `9e62b730-f083-11f1-9c7c-105107154b0e`
- **Isi ADLS sekarang**: bronze 38 blob, processed 33, metadata 13, silver 160, gold 11, audit 23
- **Dashboard + Gold API + Prediction API live** di satu Azure Functions (https://func-ihmi.azurewebsites.net/) — diverifikasi 5 Desember 2026
