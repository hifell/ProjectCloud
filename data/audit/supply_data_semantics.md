# Semantik Data BP Tapera SUP-001

Generated: 2026-11-30T05:12:44+00:00
Sumber: `data/raw/bp_tapera/sup-001_data-supply-perumahan.csv` (SHA-256 diverifikasi pada pipeline Silver)

## 1. Struktur terverifikasi

| Aspek | Nilai |
|---|---|
| Baris x kolom | 274825 x 20 |
| Grain terverifikasi | perumahan, pengembang, tipe_rumah, bulan |
| Duplikat grain | 40 |
| Duplikat baris penuh | 2 |
| Periode `updatedAt` | 2020-06-01 s.d. 2026-11-01 (78 bulan) |
| Proyek / pengembang / kecamatan | 33870 / 14622 / 2571 |
| Provinsi / kabupaten / tipe | 38 / 457 / 2 |

## 2. Rekonsiliasi angka unit

| Komponen | Nilai |
|---|---|
| Total rekaman unit (sum 10 kolom status) | **3,390,013** |
| Angka 3,390,002 yang sebelumnya dipakai | 3,390,002 |
| Selisih | 11 |

Rekonsiliasi per kolom status:

| Subsidi-Kavling | 844,740 |
| Subsidi-Pembangunan | 7,240 |
| Subsidi-Dibooking | 28,683 |
| Subsidi-Ready | 44,106 |
| Subsidi-Terjual | 1,890,538 |
| Komersil | 247,318 |
| Komersil-Pembangunan | 1,809 |
| Komersil-Dibooking | 15,274 |
| Komersil-Tersedia | 1,737 |
| Komersil-Terjual | 308,568 |

**Makna angka**: 3,390,013 adalah jumlah rekaman status (unit x status),
bukan stok aktif pada satu titik waktu. Angka ini cocok dengan klaim "~3.39 juta unit terdaftar"
milik BP Tapera, sehingga yang terverifikasi adalah **total unit yang pernah terdaftar**,
bukan "stok belum terjual".

## 3. Uji: apakah `updatedAt: Month` itu periode laporan?

| Uji | Hasil | Arti |
|---|---|---|
| Bulan per proyek | min 1, median 6.0, maks 62 | satu proyek muncul di banyak bulan |
| Proyek dengan >1 bulan | 31115 dari 34468 | bukan snapshot bulunan per unit |
| Monotonicitas `Subsidi-Terjual` | naik/tetap: 7905, pernah turun: 23210 | **bukan** counter kumulatif; baris tidak menggambarkan populasi unit yang sama |
| Uji hitung ganda | sum per bulan 1,890,538 vs max per proyek 1,089,888 (faktor 1.735x) | menjumlahkan antar bulan menghitung ulang unit yang statusnya berubah |
| Proyek dengan sum > max | 24277 | bukan pembulatan, memang ada duplikasi lintas bulan |
| Id unit tersedia? | tidak (hanya id lokasi per perumahan) | stok per unit tidak dapat ditelusuri |

## 3b. Definisi metrik (kelas metrik)

| Metrik / kolom | Kelas | Arti | Boleh dipakai sebagai stok? |
|---|---|---|---|
| `total_units_recorded` (fact_supply_event) | `administrative_status_record` | jumlah unit pada satu rekaman status (proyek x bulan x status) | **tidak** |
| `Subsidi-*`, `Komersil-*` | `administrative_status_record` | jumlah unit per status pada rekaman tersebut | **tidak** |
| `fact_supply_project_latest.*` | `administrative_status_record` | status terakhir yang tercatat per proyek | **tidak** (bukan snapshot resmi, berubah tiap pembaruan sumber) |
| `fact_supply_*_latest_state.*` | `administrative_status_record` | agregasi state terakhir per wilayah/pengembang | **tidak** |
| `fact_supply_*_monthly_events.*` | `administrative_status_record` | jumlah rekaman event per bulan | **tidak** (menjumlahkan lintas bulan menghitung ulang unit) |
| `fact_supply_snapshot` | - | **tidak dibuat** | tidak ada, karena stok historis tidak dapat direkonstruksi (tanpa id unit) |

Angka 3,390,013 (rekaman status) adalah **indikator administratif** - ia mendekati "unit yang
pernah terdaftar", bukan "unit yang saat ini belum terjual". Nilainya juga bergerak mengikuti
pembaruan di server Tapera (perbandingan dua unduhan: 3.390.002 -> 3.390.013).

## 4. Klasifikasi

**rekaman status berkala per proyek (periodic project status record) - bukan snapshot stok bulunan, bukan event log unit-level**

- Snapshot stok bulanan: **tidak tersedia**.
- Event/perubahan status: **ya** - status per proyek per bulan.
- Rekonstruksi stok historis: **tidak valid** tanpa id unit; dokumentasi resmi Tapera tidak tersedia di portal (halaman "Panduan"/"Ketentuan Penggunaan" kosong/404), sehingga definisi kolom hanya bisa disimpulkan dari pola data.

Kolom 'updatedAt: Month' adalah waktu pencatatan/pembaruan status, bukan periode stok. Bukti: satu proyek muncul di banyak bulan (median 6, maks 62); jumlah 'Terjual' naik DAN turun antar bulan pada mayoritas proyek, sehingga baris-baris itu tidak menggambarkan satu populasi unit yang sama; menjumlahkan antar bulan memberi angka 1,7x lebih besar dari jumlah unit unik; dan tidak ada id unit maupun id_lokasi di file publikasi, sehingga unit tidak dapat ditelusuri. Karena itu stok historis per bulan TIDAK dapat direkonstruksi secara valid. Yang boleh dipakai: (a) rekaman status per proyek-bulan, (b) state terakhir per proyek.

## 5. Tabel Silver yang dibangun

| Tabel | Isi | Catatan |
|---|---|---|
| `fact_supply_event` | 274,825 baris (proyek x pengembang x tipe x bulan) + 10 kolom status + kode wilayah + flag mapping | data_nature = `status_change_record`; `is_stock_snapshot` = false; `duplicate_grain_flag` menandai 79 baris konflik (39 kelompok kunci) |
| `fact_supply_project_latest` | 34,470 baris (state terakhir per proyek x tipe) | `latest_recorded_state`; bukan snapshot resmi |

Yang **tidak** dibuat: `fact_supply_snapshot` historis. Pembuatannya akan menjadi data palsu.

## 6. Aturan pakai di Silver/Gold

1. Menjumlahkan `fact_supply_event` per bulan secara langsung **dilarang** (menghitung ulang unit).
2. Untuk view "stok per bulan", gunakan `fact_supply_project_latest` (snapshot state terakhir) dan labeli
   sebagai "state terakhir yang tercatat", bukan stok historis.
3. Untuk view "unit terjual kumulatif", ambil `max` per proyek dari `fact_supply_event`, bukan `sum`.
4. Setiap baris membawa `geography_mapping_status`; baris `unmatched` tidak boleh masuk join produksi.
