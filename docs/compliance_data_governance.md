# Kepatuhan Data & Tata Kelola - ProjectCloud

Status: disusun 2026-12-08. Berlaku untuk seluruh artefak proyek: repo GitHub
private, resource Azure `rg-projectcloud`, dan data yang diproses di therein.

Dokumen ini menjawab dua hal yang diminta rubrik RPS "Cloud Big Data" pada
Aspek 7 (Keamanan & Governance) dan Materi Pertemuan 14 (kepatuhan data
GDPR/UU PDP + Well-Architected Framework).

---

## 1. Data yang diproses dan klasifikasinya

Tidak ada data pribadi individu yang diproses. Semua sumber adalah data
statistik agregat dari lembaga publik.

| Lapisan | Sumber | Grain | Klasifikasi | Dasar hukum |
|---|---|---|---|---|
| Bronze | Bank Indonesia (SHPR/IHPR Primer) | indeks harga properti per wilayah per kuartal | Non-pribadi, agregat | Data publik, tidak ada data pribadi |
| Bronze | BP Tapera (SUP-001..007) | proyek perumahan agregat per wilayah | Non-pribadi, agregat | Data publik, CC-BY-4.0 |
| Bronze | BPS (StatPer 2026, IHPP 2025) | backlog & kondisi perumahan per wilayah | Non-pribadi, agregat | Data publik |
| Silver | turunan Bronze + validasi | per (wilayah, periode) | Non-pribadi, agregat | Turunan, bukan data baru |
| Gold | 10 tabel final terkontrak | fact & dimension siap analisis | Non-pribadi, agregat | Turunan, sudah di-audit |
| ML | feature table + model | per (wilayah, periode) | Non-pribadi, agregat | Turunan Gold |

**Kesimpulan:** UU PDP No. 27/2022 tidak mewajibkan persetujuan subjek data
karena tidak ada data pribadi yang diproses. Yang berlaku adalah **prinsip
pemrosesan data yang sah** dan kewajiban transparansi.

## 2. GDPR - penilaian kesesuaian

Data yang diproses **tidak masuk ruang lingkup GDPR** (mEU). Tidak ada data
pribadi subjek EU, tidak ada transfer data ke EU, tidak ada data biometrik,
dan tidak ada profiling individu. Prinsip GDPR tetap dijadikan pedoman
internaal karena diminta RPS:

| Prinsip GDPR | Penerapan di ProjectCloud |
|---|---|
| lawfully processed | Dasar: data publik dari lembaga negara + keperluan akademik |
| purpose limitation | Satu tujuan: analisis pasar perumahan Indonesia. Tidak ada |
| data minimisation | Hanya kolom yang dibutuhkan Gold; tidak ada kolom identitas |
| accuracy | Validator Silver 270 PASS + quality rules Gold |
| storage limitation | Retensi log 30 hari (Log Analytics), repo private |
| integrity & confidentiality | TLS/HTTPS-only, RBAC per container, managed identity, Key Vault |
| accountability | Run registry ADF, audit JSON per batch, BUKTI.md, evidence cloud |

## 3. Kontrol keamanan yang benar-benar terpasang

### 3.1 Identitas & RBAC (Zero Trust)

- Tidak ada kredensial statis di repo. Semua akses antar-layanan memakai
  **managed identity** (MSI).
- **12 role assignment** per-container di storage account
  (`stgprojectcloud`): Storage Blob Data Contributor untuk managed identity
  Synapse workspace dan ADF, di 6 container (`bronze`, `silver`, `gold`,
  `processed`, `metadata`, `audit`). Bukti:
  `data/audit/cloud/azure_evidence_*.json` → `storage_role_assignments`.
- **RBAC Synapse workspace**: Azure Synapse Contributor, Storage Blob Data
  Contributor, Reader - diberikan ke MSI workspace, bukan ke akun pribadi.
- **Key Vault**: `kv-projectcloud` menyimpan secret API Synapse dengan RBAC
  untuk managed identity, bukan secret statis.
- **Least privilege**: tiap container punya scope sendiri. Pipeline Silver
  tidak punya hak tulis ke `gold` kecuali lewat activity Gold yang
  dijalankan dengan MSI yang sama tetapi target path terpisah.

### 3.2 Enkripsi

| Lapisan | Mekanisme | Status |
|---|---|---|
| At rest (ADLS) | Microsoft-managed key, HTTPS-only (TLS 1.2+) | Aktif |
| At rest (SQL Serverless Synapse) | Service-managed encryption | Aktif |
| In transit (Function App) | HTTPS-only enforced, HTTP redirect | Aktif |
| In transit (ADF ↔ Synapse) | MSI + TLS | Aktif |
| Secret | Key Vault + RBAC | Aktif |

### 3.3 Audit trail

- **ADF run registry**: setiap run pipeline tercatat dengan status, waktu
  mulai/selesai, dan activity per tahap.
- **Audit JSON streaming**: `silver/stream/stream_delta_audit.json` di ADLS
  berisi daftar batch, jumlah baris, watermark event-time, dan hasil
  quality check per batch.
- **Validator Silver**: `data/audit/silver_validation_summary.json` -
  270 PASS, 40 WARNING, 0 ERROR.
- **Gold contract check**: `data/audit/gold_contract_consistency_check.json`.
- **Bukti cloud**: `data/audit/cloud/azure_evidence_*.json` - resource,
  trigger, run, role assignment, jumlah blob per container.

### 3.4 Jaringan

- Public network access untuk Synapse workspace dan storage account
  **Enabled** (default tenant), namun akses tulis hanya lewat MSI.
- Function App `func-ihmi` memakai route prefix kosong agar dashboard statis
  dan API berada pada satu origin (menghindari CORS dan parameter URL yang
  bocor).

## 4. Klasifikasi data & kebijakan repository

Lihat `docs/data_distribution_policy.md` untuk detail lisensi per sumber
(BI: tanpa lisensi redistribusi; BPS: atribusi wajib; Tapera: CC-BY-4.0).

Aturan yang berlaku:

- Repository **wajib private**. Tidak boleh di-fork, di-seed, atau
  dipublikasikan ke paste site / dataset viewer pihak ketiga.
- Atribusi wajib dicantumkan di setiap keluaran yang memakai data BI, BPS,
  atau Tapera (lihat "Aturan atribusi" di dokumen tersebut).
- Tidak ada klaim stok rumah, keterjangkauan, atau return investasi yang
  tidak didukung data.

## 5. Well-Architected Framework - lima pilar

| Pilar | Penerapan konkret di ProjectCloud |
|---|---|
| **Cost Optimization** | Spark pool 3 node Small + auto-pause 5 menit. Trigger ADF dibatasi jendela (bukan 24/7). Ephemeral Synapse SQL, bukan dedicated pool. Tagging resource + dokumen estimasi biaya (`docs/cloud_architecture.md` §biaya). |
| **Security** | MSI tanpa secret, RBAC per container, Key Vault, TLS-only, TTL token AAD, managed identity untuk semua service. |
| **Reliability** | Delta Lake ACID (transaksi atomik), checkpoint streaming di ADLS (resume setelah restart), idempotency (MERGE dengan kunci bisnis + guard vintage), retry policy di activity ADF, dead-letter-equivalent: batch yang gagal quality check dilewati dan dicatat di audit, bukan ditimpa diam-diam. |
| **Operational Excellence** | Pipeline Bronze→Silver→Gold sebagai satu pipeline ADF dengan gate (Silver hanya jalan bila checksum Bronze cocok). Run registry, audit JSON per batch, validator otomatis Silver 270 PASS / Gold 132 PASS, skrip replay ML 5 siklus, deployment via skrip idempoten. |
| **Performance Efficiency** | Delta MERGE (upsert, bukan rewrite penuh), OPTIMIZE ZORDER, partisi Delta, filter pushdown di SQL serverless, `maxFilesPerTrigger=1` untuk micro-batch kecil, cache Spark pool 50 GB. |

## 6. Known limitation yang jujur

1. **Audit trail terpusat belum aktif.** Diagnostic settings (ADF, storage,
   Function App → Log Analytics) belum dikonfigurasi, sehingga log
   platform belum terkumpul di satu workspace. Yang ada sekarang adalah
   run registry ADF dan audit JSON di ADLS - cukup untuk rekonstruksi
   pipeline, belum untuk audit akses data.
2. **Function App memakai `AuthLevel.ANONYMOUS`.** Endpoint API Gold dan
   Prediksi dapat diakses publik. Alasan: dashboard harus bisa dibuka tanpa
   login saat presentasi. Mitigasi: API hanya mengembalikan data agregat
   non-pribadi, dan privat data tidak ada. Rekomendasi: pindah ke
   `AuthLevel.FUNCTION` + kunci pada deploy produksi.
3. **Belum ada Microsoft Purview.** Katalog data dan lineage masih berupa
   dokumen (`docs/gold_data_contracts.md`, `docs/Source_Registry.md`),
   bukan metadata terindeks di Purview.
4. **Retention data di ADLS tidak diautomasi.** Ada kebijakan retensi log 30
   hari, tetapi blob Bronze/Silver/Gold tidak punya lifecycle rule.
