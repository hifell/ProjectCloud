# Kebijakan Distribusi Data - ProjectCloud

Status: disusun 2026-11-19, sudah diverifikasi terhadap sumber resmi.
Diperbarui 2026-11-29: dua tabel Gold turunan BI **dipindahkan ke dalam repo**.
Repository: **Private** - hanya collaborator yang ditambahkan yang bisa melihat.

## Ringkasan

| Sumber | Tabel Gold turunan | Lisensi / dasar distribusi | Status di repo |
|---|---|---|---|
| BP Tapera (SUP-001 s.d. 007) | `gold_supply_project_latest`, sebagian `dim_geo` (district), `dim_period` | **CC-BY-4.0** (Visibilitas Publik, akses file terbuka di `opendata.tapera.go.id`) | **Termasuk** |
| BPS (StatPer 2026, IHPP 2025) | `gold_housing_backlog`, `gold_housing_condition`, `gold_socioeconomic` | Ketentuan Penggunaan BPS: konten gratis & non-eksklusif, penggunaan data komersial/nonkomersial diizinkan, **penyalinan & distribusi diizinkan, atribusi wajib** | **Termasuk** |
| Bank Indonesia (SHPR / IHPR Primer) | `gold_price_index`, `gold_price_growth` | Halaman publikasi hanya memuat "©2026 Bank Indonesia"; **tidak ada lisensi data terbuka atau pernyataan hak redistribusi**. Pada `docs/Source_Registry.md` status hak redistribusi dicatat UNVERIFIED | **Termasuk (keputusan owner 2026-11-29)** - repo private, siap pakaiAnggota 2 |

## Keputusan owner 2026-11-29: dua tabel BI masuk repo

`data/gold/parquet/gold_price_index.parquet` dan
`data/gold/parquet/gold_price_growth.parquet` **sudah di-commit** ke repository
private atas keputusan pemilik repo, atas dasar:

- repository bersifat **private** dengan collaborator terbatas - ini bukan
  distribusi publik;
- file asal berasal dari ZIP publik Bank Indonesia yang diunduh gratis, tanpa
  autentikasi;
- tujuan proyek bersifat pendidikan/akademik, seluruh anggota tim adalah
  penerima resmi data;
- Catatan: data tidak diubah untuk keperluan upload - file di mesin lokal tetap
  utuh, hanya aturan `.gitignore` yang dilepas.

**Yang tetap berlaku:**

- Repository **wajib tetap private**. Jangan pernah dibuat public, jangan
  di-fork ke repo publik, jangan di-seed ke layanan pihak ketiga yang
  menyalin konten (paste site, dataset viewer publik).
- Atribusi BI tetap wajib di setiap keluaran yang memakai kedua tabel itu
  (lihat "Aturan atribusi").
- Komentar di `.gitignore` sengaja menjelaskan bahwa file-file ini masuk atas
  keputusan owner, bukan karena lisensinya terverifikasi - supaya tidak ada
  yang mengira status hak redistribusi sudah berubah.
- Keberadaan file di Git berarti file **tidak dapat ditarik sepenuhnya** dari
  riwayat commit. Penghapusan di commit berikutnya tidak menghapus salinan di
  commit lama.

Artefak audit turunan BI yang **tetap tidak di-commit**:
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
- Tidak mempublikasikan turunan SHPR (termasuk kedua tabel harga BI) ke
  repository publik, paste site, atau layanan dataset viewer pihak ketiga.
  Repository harus tetap private.
- Tidak boleh mengklaim stok rumah, keterjangkauan, atau return investasi yang
  tidak didukung data (lihat `docs/anggota_2_data_handoff.md`).
