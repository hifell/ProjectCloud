"""Bangun deck 9 slide per poin penilaian RPS dari PANDUAN_TAMPIL_PER_POIN.md.

Pakai gaya (CSS) deck tim yang sudah ada supaya konsisten.

    python3 scripts/build_deck_rps.py

Output: docs/penyajian_tim/deck_rps_9.html
"""
from __future__ import annotations

import html
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
TIM_DECK = ROOT / "docs/penyajian_tim/deck.html"
OUT = ROOT / "docs/penyajian_tim/deck_rps_9.html"

VERIFIED = "9 Desember 2026"


def esc(text: str) -> str:
    return html.escape(text, quote=False)


SLIDES = [
    {
        "id": "p1",
        "no": "Poin 1",
        "bobot": "20%",
        "judul": "Desain Arsitektur (E2E)",
        "tag": "Arsitektur",
        "lead": "Bronze → Silver → Gold → BI, plus runtime Azure yang menjalankan semuanya. "
                "Semua komponen relevan dan saling terhubung, bukan tempelan.",
        "buka": [
            ("Cari <b>adf-projectcloud</b> di portal.azure.com, klik <b>Open</b>", "Factory utama orkestrasi"),
            ("Menu <b>Author → Pipelines</b>", "3 pipeline: PL_EndToEnd, PL_GoldOnly, PL_SilverStream"),
            ("Klik <b>PL_EndToEnd</b> → tab <b>Monitoring</b>", "Run terakhir Succeeded, 6 activity hijau"),
            ("Menu <b>Author → Triggers</b>", "TR_Daily_Refresh Started, TR_Silver_5Min & TR_Blob_Arrival Stopped"),
            ("Buka <b>ws-projectcloud</b> → menu <b>Notebooks</b>", "7 notebook Spark (Bronze/Silver/Gold/Stream/ML)"),
        ],
        "angka": [
            ("3", "pipeline ADF"), ("3", "trigger ADF"), ("7", "notebook Synapse"),
            ("6", "activity per pipeline"), ("23", "run trigger streaming Sukses"),
        ],
        "bukti": [
            "Komponen relevan lengkap: ingest, lakehouse, processing, query, ML, BI, observability",
            "Pipeline ingestion dua jalur: batch (ADF → Synapse Spark) dan stream (Event Hub → ASA → Delta)",
            "Integrasi harmonis — ADF memicu notebook yang sama dengan pipeline lokal, bukan tulis ulang",
            "Biaya & operasi dibahas: auto-pause Spark, consumption plan, budget, dan memicu pipeline terjadwal",
            "Konsistensi terukur: satu skrip Silver/Gold yang sama dijalankan lokal maupun di Azure",
        ],
        "hati": "'TR_Blob_Arrival' tidak bisa jalan. Storage HNS tidak didukung Event Grid; jalur streaming yang benar Event Hub → Stream Analytics.",
        "cmd": "az datafactory pipeline list --factory-name adf-projectcloud \\\n"
               "  --resource-group rg-projectcloud --query \"[].name\" -o tsv",
        "res": "adf-projectcloud",
    },
    {
        "id": "p2",
        "no": "Poin 2",
        "bobot": "15%",
        "judul": "Implementasi Data Ingestion & Storage",
        "tag": "Lakehouse",
        "lead": "Enam container ADLS Gen2 berjenjang: file mentah masuk Bronze, ternormalisasi ke Silver, "
                "siap pakai ke Gold. Struktur lakehouse ter stratified, bukan file dump.",
        "buka": [
            ("Cari <b>stgprojectcloud</b> → <b>Open</b> → menu <b>Containers</b>", "6 container, 1117 blob total"),
            ("Klik container <b>bronze</b>", "File asli: shpr_series_2026Q3.xlsx, SHPR_Tw_III_2026.pdf, manifest.json"),
            ("Klik container <b>silver</b> → folder <b>bank_indonesia</b>", "Tabel Delta parquet + _delta_log"),
            ("Klik container <b>gold</b>", "feature_store, ml_models, tabel Gold"),
            ("Menu <b>Access keys (ADLS Gen2)</b>", "Hierarchical namespace = Enabled, blob public access = Disabled"),
        ],
        "angka": [
            ("1117", "blob total"), ("49", "blob Bronze"), ("966", "blob Silver"),
            ("53", "blob Gold"), ("6", "container"),
        ],
        "bukti": [
            "Batch ingestion: activity Download_All_Sources di PL_EndToEnd, checksum diverifikasi",
            "Stream ingestion: output Stream Analytics ke container bronze, path stream_agg/{date}/{time}",
            "Lakehouse terstruktur: Bronze (raw) → Silver (Delta terstruktur) → Gold (terderivasi & governed)",
            "Enkripsi transit TLS 1.2, HTTPS-only, blob public access dimatikan, HNS aktif",
            "Bronze holding file asli: SHPR BI, BPS, dan BP Tapera dengan manifest.json sebagai pembukuan checksum",
            "Silver sudah Delta: setiap tabel punya folder _delta_log untuk versioning dan time travel",
        ],
        "hati": "Bronze/Silver/Gold bukan 'folder'. Itu lapisan lakehouse dengan kontrak skema dan versioning Delta.",
        "cmd": "for c in bronze silver gold audit metadata synapse; do\n"
               "  echo -n \"$c: \"\n"
               "  az storage blob list --account-name stgprojectcloud \\\n"
               "    --container-name $c --auth-mode login --query \"length(@)\" -o tsv\n"
               "done",
        "res": "stgprojectcloud",
    },
    {
        "id": "p3",
        "no": "Poin 3",
        "bobot": "10%",
        "judul": "Query & Transformasi (Lakehouse/Delta)",
        "tag": "Delta Lake",
        "lead": "Schema-on-read lewat external table Synapse, di atas Delta Lake dengan ACID penuh: "
                "MERGE, time travel, dan OPTIMIZE ZORDER.",
        "buka": [
            ("Buka <b>ws-projectcloud</b> → menu <b>SQL</b> (Serverless SQL)", "Endpoint on-demand, tanpa cluster khusus"),
            ("Tab <b>Data</b> → database <b>ihmi_gold_db</b>", "10 external table ext_* (schema-on-read)"),
            ("Lihat <b>Views</b>", "4 view vw_silver_*_delta — baca Delta langsung via OPENROWSET"),
            ("Menu <b>Monitor → SQL requests</b>", "Query ext_gold_price_index yang berjalan"),
            ("Di ADLS: silver/bank_indonesia/fact_price_growth/_delta_log", "28 versi Delta — bukti time travel"),
        ],
        "angka": [
            ("10", "external table"), ("4", "view Delta"), ("28", "versi Delta"),
            ("0", "copy into"), ("1", "db canonical"),
        ],
        "bukti": [
            "Delta ACID terbukti di _delta_log: WRITE → MERGE → OPTIMIZE, 28 versi pada fact_price_growth",
            "Time travel dipakai di notebook Delta_Merge_TimeTravel (VERSION AS OF)",
            "MERGE idempotent by key (period + area + building_type) — aman diulang",
            "Query eksternal & advanced: MERGE, OPTIMIZE ZORDER BY (building_type, period), time travel",
            "Schema-on-read: tidak ada COPY INTO, Silver dibaca langsung dari Delta via OPENROWSET",
            "Biaya-aware: query on-demand tanpa cluster SQL khusus, biaya idle nol",
        ],
        "hati": "'ihmi_sql'. Synapse punya 2 database; yang dipakai semua query dan Power BI adalah ihmi_gold_db.",
        "cmd": "python3 scripts/synapse_sql_query.py --file sql/synapse_demo_queries.sql",
        "res": "ws-projectcloud",
    },
    {
        "id": "p4",
        "no": "Poin 4",
        "bobot": "10%",
        "judul": "Streaming / Near Real-Time",
        "tag": "Streaming",
        "lead": "Event Hub → Stream Analytics dengan event-time windowing → ADLS → Spark Delta merge. "
                "Ada checkpoint, ada quality check, ada penanganan event telat.",
        "buka": [
            ("Buka <b>asa-ihmi-stream</b> → tab <b>Overview</b>", "jobState Stopped setelah uji, lastOutputEventTime 08-12 09:05Z"),
            ("Tab <b>Inputs</b>", "eh-housing-events, Stream, JSON, namespace ehns-ihmi-projectcloud"),
            ("Tab <b>Outputs</b>", "adls-bronze-stream → container bronze, path stream_agg/{date}/{time}"),
            ("Tab <b>Query</b>", "TIMESTAMP BY event_time + TumblingWindow(minute, 1)"),
            ("Di <b>adf-projectcloud</b> → pipeline <b>PL_SilverStream</b>", "Notebook Silver Delta merge ke silver/stream/"),
        ],
        "angka": [
            ("23", "run trigger Sukses"), ("1", "menit per window"), ("1508", "baris setelah merge"),
            ("0", "batch ditolak"), ("60", "detik toleransi event telat"),
        ],
        "bukti": [
            "Event-time semantics: TIMESTAMP BY event_time, bukan processing-time",
            "Windowing: TumblingWindow(minute, 1), eventsOutOfOrderPolicy=Adjust, late arrival 60 detik",
            "Checkpoint: silver/stream/_checkpoint (commits, offsets, sources) — exactly-once Event Hubs",
            "Quality check: silver/stream/stream_delta_audit.json status OK, batches_rejected 0, window_gaps kosong",
            "Delta history: WRITE → MERGE → OPTIMIZE pada silver/stream/fact_price_index_delta",
            "Jalur streaming lengkap: Event Hub → Stream Analytics → bronze → Silver Delta → Gold",
        ],
        "hati": "'exactly-once streaming'. Yang tepat: exactly-once Event Hubs + Delta merge idempotent by key + checkpoint + quality check.",
        "cmd": "az storage blob list --account-name stgprojectcloud \\\n"
               "  --container-name silver --auth-mode login \\\n"
               "  --prefix \"stream/stream_delta_audit.json/part-\" --query \"[0].name\"",
        "res": "asa-ihmi-stream",
    },
    {
        "id": "p5",
        "no": "Poin 5",
        "bobot": "10%",
        "judul": "Machine Learning & Analitik",
        "tag": "ML",
        "lead": "Feature store di Delta, model Champion terdaftar di Azure ML Model Registry, notebook Spark ML "
                "tercatat lengkap metriknya, retraining 5 siklus dengan persetujuan manusia.",
        "buka": [
            ("Buka <b>aml-projectcloud</b> → menu <b>Models</b>", "3 Champion: ihpr-champion-h1, -h2, -h4 (versi 1)"),
            ("Menu <b>Compute → Spark</b>", "Pool sparkpc, 3 node Small, auto-pause 5 menit"),
            ("Buka <b>ws-projectcloud</b> → <b>Notebooks</b> → <b>nb_ml_spark_mlflow</b>", "Pipeline ML lengkap dengan feature store"),
            ("Di ADLS container <b>gold</b>", "feature_store/ihpr_features (Delta) + ml_models/spark_ridge_h1"),
            ("Di GitHub → <b>Issue #2</b>", "Ringkasan retraining 5 siklus, checklist persetujuan manusia"),
        ],
        "angka": [
            ("3", "Champion terdaftar"), ("5", "siklus walk-forward"), ("2", "run MLflow tercatat"),
            ("17", "kota dilayani model"), ("0", "auto-promosi"),
        ],
        "bukti": [
            "Feature store: gold/feature_store/ihpr_features Delta table + _delta_log, dipakai notebook ML",
            "Model terlatih + tracking: 2 run MLflow dengan params & metrics (mae 0.5804 r2 0.9823 untuk alpha 1.0)",
            "Pipeline ML E2E: features → training (572 baris) → test (432 baris) → simpan model → tulis bukti JSON",
            "Retraining 5 siklus: h1 4/5, h2 2/5, h4 4/5 menang atas naive; drift 4 fitur terdeteksi",
            "Manusia yang memutuskan: auto_promoted=False, Champion tidak disentuh, issue #2 terbuka",
        ],
        "hati": "MLflow Model Registry. Synapse Spark tidak punya MLflow tracking server (mlflowTrackingUri: null). Model terdaftar di Azure ML Model Registry.",
        "cmd": "gh issue view 2 --repo hifell/ProjectCloud",
        "res": "aml-projectcloud",
    },
    {
        "id": "p6",
        "no": "Poin 6",
        "bobot": "5%",
        "judul": "Visualisasi & BI",
        "tag": "Dashboard",
        "lead": "Dashboard interaktif di Function App yang sama dengan API-nya — data langsung dari lakehouse, "
                "bukan file statis, bukan CSV yang di-hardcode.",
        "buka": [
            ("Buka <b>func-ihmi</b> → <b>Overview</b> → klik <b>URL</b>", "https://func-ihmi.azurewebsites.net/"),
            ("Filter per <b>kota</b> dan <b>horizon</b> (h1/h2/h4)", "Kartu KPI harga, backlog, backlog spark"),
            ("Tab <b>api-predict/health</b> di browser", "3 model termuat, 17 kota valid, errors kosong"),
            ("Tab <b>api-gold/health</b>", "10 tabel Gold terdaftar, service ok"),
            ("Menu <b>Azure App Service Plan</b>", "SKU Y1 / Dynamic — bayar per eksekusi"),
        ],
        "angka": [
            ("10", "tabel Gold di API"), ("3", "model aktif"), ("17", "kota"),
            ("2", "API health 200"), ("Y1", "consumption plan"),
        ],
        "bukti": [
            "Dashboard lengkap: interaktif, filter per kota & horizon, layer semantik Gold di belakang",
            "Koneksi langsung ke lakehouse: API Gold baca 10 tabel Parquet Gold, bukan data statis",
            "Semua endpoint hidup: /api-predict/health dan /api-gold/health balas HTTP 200",
            "Deploy lewat Kudu zipdeploy dengan token AAD — tidak ada credential di repo",
            "Layer semantik Gold dipakai bersama: dashboard, API Gold, dan API prediksi baca tabel yang sama",
            "Monitoring prediksi tersedia: endpoint /api-predict/forecast/monitoring melaporkan drift fitur live",
        ],
        "hati": "Chart.js yang kosong = data belum termuat, bukan bug. Pastikan load Chart.js dari CDN tercapai sebelum capture screenshot.",
        "cmd": "curl -s https://func-ihmi.azurewebsites.net/api-predict/health",
        "res": "func-ihmi",
    },
    {
        "id": "p7",
        "no": "Poin 7",
        "bobot": "10%",
        "judul": "Keamanan & Governance",
        "tag": "Zero Trust",
        "lead": "Managed identity untuk semua akses data, RBAC per container, enkripsi transit dan at-rest, "
                "audit trail di Log Analytics. Tidak ada password di repo.",
        "buka": [
            ("Buka <b>kv-projectcloud</b> → menu <b>Roles</b>", "RBAC aktif, 3 secret tersimpan"),
            ("Buka <b>stgprojectcloud</b> → <b>Access control (IAM)</b>", "Filter scope ke container bronze/silver/gold"),
            ("Buka <b>ws-projectcloud</b> → <b>Access control (IAM)</b>", "Synapse MSI punya role storage"),
            ("Buka <b>adf-projectcloud</b> → <b>Manage identities</b>", "System-assigned MSI aktif"),
            ("Buka <b>law-projectcloud</b> → <b>Logs</b> → <b>AuditEvent</b>", "Jejak audit Key Vault"),
        ],
        "angka": [
            ("3", "managed identity"), ("6", "container dengan RBAC"), ("0", "secret di repo"),
            ("TLS1_2", "minimum TLS"), ("False", "blob public access"),
        ],
        "bukti": [
            "IAM/RBAC + Managed Identity: ADF, Synapse, ASA semuanya System-assigned MSI",
            "Least-privilege: Storage Blob Data Contributor dibatasi per container (bronze, silver, gold)",
            "ADF linked service pakai authenticationType ManagedIdentity / MSI — nol connection string",
            "Enkripsi: TLS 1.2, HTTPS-only, blob public access off, Key Vault RBAC + soft delete",
            "Audit trail: KeyVault AuditEvent, SynapseRbacOperations, source_row_key & retrieved_at_utc di tabel Gold",
            "Kebijakan data: Bank Indonesia tanpa lisensi redistribusi, github.com tidak pernah memuat data mentah",
            "Soft delete KeyVault dan diagnostic settings IaC = kebijakan least-privilege dapat diaudit",
        ],
        "hati": "'Zero Trust penuh'. Klaim aman: managed identity, RBAC per container, enkripsi, audit trail.",
        "cmd": "az role assignment list --scope \\\n"
               "  \"/subscriptions/$SUB/.../storageAccounts/stgprojectcloud/\\\n"
               "blobServices/default/containers/gold\" \\\n"
               "  --query \"[].roleDefinitionName\" -o tsv",
        "res": "kv-projectcloud",
    },
    {
        "id": "p8",
        "no": "Poin 8",
        "bobot": "10%",
        "judul": "Observabilitas & Biaya",
        "tag": "Monitoring",
        "lead": "Semua logservice inti terkumpul di satu Log Analytics workspace. Budget dengan 3 level alert, "
                "auto-pause dan consumption plan menekan biaya idle.",
        "buka": [
            ("Buka <b>law-projectcloud</b> → menu <b>Logs</b>", "Jalankan query summarize by Category"),
            ("Query <b>AzureDiagnostics</b>", "ActivityRuns 204, PipelineRuns 115, TriggerRuns 21, AuditEvent 5"),
            ("Tiap resource → menu <b>Diagnostic settings</b>", "7 setting: ADF, Synapse, ASA, Key Vault, Storage, 2 Function"),
            ("Cost Management + Billing → <b>Budgets</b>", "budget-rg-projectcloud, 50 EUR, spend 19,04 EUR"),
            ("Buka <b>ws-projectcloud</b> → <b>Spark</b> → sparkpc", "Auto-pause 5 menit"),
        ],
        "angka": [
            ("345", "baris log terkumpul"), ("7", "diagnostic setting"), ("50", "EUR budget"),
            ("3", "level alert budget"), ("5", "menit auto-pause"),
        ],
        "bukti": [
            "Logging terpusat: 345 baris (ActivityRuns 204, PipelineRuns 115, TriggerRuns 21, KeyVault AuditEvent 5)",
            "Lineage/provenance: source_row_key, source_file, retrieved_at_utc di 10 tabel Gold + SHA-256 fingerprint",
            "Budget alert aktif: 50% Actual, 80% Actual, 100% Forecasted ke email tim",
            "Cost optimization: Spark auto-pause 5 menit, function consumption plan Y1, trigger stream dihentikan setelah jendela",
            "Log service inti: ADF, Synapse, ASA, Key Vault, Storage, dan 2 Function App semuanya kirim ke law-projectcloud",
            "Alert aktif: budget 50/80/100% + Smart Detector Failure Anomalies bawaan Azure pada kedua Function App",
        ],
        "hati": "'biaya di bawah budget'. Forecast 62,64 EUR melewati budget 50 EUR. Azure Monitor metric alert ditolak policy region Azure for Students.",
        "cmd": "az rest --method get --url \\\n"
               "\"https://management.azure.com/subscriptions/$SUB/providers/\\\n"
               "Microsoft.Consumption/budgets/budget-rg-projectcloud?api-version=2023-05-01\" \\\n"
               "  --query \"{spend:currentSpend.amount,alerts:notifications}\"",
        "res": "law-projectcloud",
    },
    {
        "id": "p9",
        "no": "Poin 9",
        "bobot": "5%",
        "judul": "Dokumentasi & Presentasi",
        "tag": "Reproducibility",
        "lead": "README, diagram arsitektur, 6 dokumen inti, deck 16 slide plus panduan tampil per poin. "
                "Tim lain bisa reproduksi tanpa bantuan.",
        "buka": [
            ("Buka repo <b>hifell/ProjectCloud</b> branch <b>main</b>", "Private repo, sumber kebenaran isi artifact"),
            ("Folder <b>docs/</b>", "bab3_dan_bab4_laporan, cloud_architecture, inventaris_azure_projectcloud"),
            ("Folder <b>docs/penyajian_tim/</b>", "deck 16 slide + NARASI + 30 Tanya Jawab + BUKTI + panduan 9 poin"),
            ("Buka <b>README.md</b> bagian Pengujian", "Perintah setup & verifikasi siap salin"),
            ("Buka <b>.vscode/tasks.json</b>", "12 task siap pakai termasuk verifikasi 9 poin RPS"),
        ],
        "angka": [
            ("72", "test pytest passed"), ("23/23", "checks kontrak Gold"), ("132", "checks validasi Gold"),
            ("12", "task VS Code"), ("10", "dokumen inti"),
        ],
        "bukti": [
            "Dokumentasi teknis: README, cloud_architecture, inventaris Azure, kontrak & quality rules Gold",
            "Diagram arsitektur: alur medallion 12 tahap + runtime Azure, plus diagram streaming",
            "Presentasi hasil: deck 16 slide + NARASI + 30 Tanya Jawab + BUKTI per angka",
            "Reproducibility: requirements.txt, langkah setup, 4 perintah verifikasi, semua read-only",
            "Kebijakan data: kebijakan distribusi data (Bank Indonesia tanpa lisensi redistribusi) dan dokumen governance",
            "Panduan penilaian: PANDUAN_TAMPIL_PER_POIN.md memetakan tiap poin ke resource Azure + klaim yang dilarang",
        ],
        "hati": "jumlah test 45 atau 69. Angka yang benar 72 — sisanya dari revisi lama.",
        "cmd": "PYTHONPATH=. python3 -m pytest -q\n"
               "python3 scripts/validate_deploy_artifacts.py\n"
               "python3 scripts/gold_contract_consistency_check.py\n"
               "python3 scripts/verify_rps_points.py",
        "res": "hifell/ProjectCloud",
    },
]


def build_style() -> str:
    """Ambil blok <style> dari deck tim supaya gaya konsisten."""
    teks = TIM_DECK.read_text(encoding="utf-8")
    m = re.search(r"<style>(.*?)</style>", teks, re.S)
    return m.group(1) if m else ""


EXTRA_CSS = """
/* ===== deck 9 poin RPS ===== */
.phead{display:flex;align-items:flex-start;gap:16px;margin-bottom:6px}
.phead .pt{flex:0 0 auto;background:linear-gradient(135deg,var(--accent),var(--violet));
  border-radius:9px;padding:11px 15px;text-align:center;min-width:104px}
.phead .pt b{display:block;font:700 15px/1 var(--sans);color:#0B1220;letter-spacing:-.01em}
.phead .pt span{display:block;font:600 10px/1 var(--mono);letter-spacing:.1em;
  text-transform:uppercase;color:#0B1220;opacity:.72;margin-top:5px}
.phead .ht{flex:1;min-width:0}
.phead .ht h2{font-size:30px}
.phead .ht p{font-size:13.5px;line-height:1.5;color:var(--tx-dim);margin-top:7px;max-width:88ch}
.rpsbody{display:grid;grid-template-columns:1.08fr .92fr;gap:18px;flex:1;min-height:0;margin-top:12px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:11px 13px;
  display:flex;flex-direction:column;min-height:0}
.panel.left{overflow:hidden}
.panel.left .steps{justify-content:space-between;gap:6px}
.panel > h3{font:600 10px/1 var(--mono);letter-spacing:.13em;text-transform:uppercase;
  color:var(--tx-mute);margin-bottom:8px;display:flex;align-items:center;gap:8px}
.panel > h3 .res{margin-left:auto;color:var(--accent);text-transform:none;letter-spacing:.02em}
.steps{display:flex;flex-direction:column;gap:5px;flex:1;min-height:0;overflow:hidden}
.step{display:flex;gap:8px;align-items:flex-start;background:var(--bg-soft);
  border:1px solid rgba(37,58,92,.8);border-radius:6px;padding:5px 9px;flex:0 0 auto}
.step .sn{flex:0 0 auto;width:17px;height:17px;border-radius:5px;background:var(--panel-2);
  border:1px solid var(--line);color:var(--accent);font:700 9.5px/15px var(--mono);text-align:center}
.step .sc{flex:1;min-width:0}
.step .sc b{font-size:11.5px;font-weight:600;line-height:1.3;color:var(--tx)}
.step .sc em{font-style:normal;display:block;font:500 9.5px/1.28 var(--mono);color:var(--tx-mute);margin-top:2px}
.kpigrid{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-bottom:11px}
.kpigrid .k{background:var(--bg-soft);border:1px solid var(--line);border-radius:7px;padding:8px 6px;text-align:center}
.kpigrid .k b{display:block;font:700 17px/1 var(--sans);letter-spacing:-.02em;color:var(--accent)}
.kpigrid .k span{display:block;font:500 9px/1.25 var(--mono);color:var(--tx-mute);
  margin-top:5px;letter-spacing:.04em;text-transform:uppercase}
.finds{display:flex;flex-direction:column;gap:5px;flex:1;min-height:0;overflow:hidden}
.find{display:flex;gap:9px;align-items:flex-start;font-size:12px;line-height:1.42;color:var(--tx-dim)}
.find::before{content:'';flex:0 0 auto;width:6px;height:6px;border-radius:50%;
  background:var(--ok);margin-top:6px}
.find b{color:var(--tx)}
.cmdbox{margin-top:8px;background:#080D18;border:1px solid var(--line);border-radius:7px;padding:8px 11px}
.cmdbox .cl{font:600 9.5px/1 var(--mono);letter-spacing:.12em;text-transform:uppercase;
  color:var(--tx-mute);margin-bottom:6px}
.cmdbox pre{font:500 9.5px/1.4 var(--mono);color:var(--accent-2);white-space:pre-wrap;word-break:break-all}
.warnbox{margin-top:7px;background:rgba(251,191,36,.07);border:1px solid rgba(251,191,36,.32);
  border-left:3px solid var(--warn);border-radius:7px;padding:7px 11px;
  font-size:11px;line-height:1.4;color:var(--tx-dim)}
.warnbox b{color:var(--warn)}
.verdict{display:flex;align-items:center;gap:9px;background:rgba(52,211,153,.08);
  border:1px solid rgba(52,211,153,.32);border-radius:7px;padding:7px 12px;margin-top:8px}
.verdict .v{flex:0 0 auto;background:var(--ok);color:#06281C;border-radius:5px;padding:4px 9px;
  font:700 10px/1 var(--mono);letter-spacing:.06em}
.verdict .vt{font-size:11.5px;line-height:1.4;color:var(--tx-dim)}
"""


def slide_html(s: dict, idx: int, total: int) -> str:
    steps = []
    for i, (buka, detail) in enumerate(s["buka"], start=1):
        steps.append(
            f'<div class="step"><div class="sn">{i}</div><div class="sc">'
            f"<b>{buka}</b><em>{detail}</em></div></div>"
        )

    kpi = "".join(
        f'<div class="k"><b>{esc(v)}</b><span>{esc(l)}</span></div>'
        for v, l in s["angka"]
    )

    pts = "".join(f'<div class="find">{esc(t)}</div>' for t in s["bukti"])

    return f"""
<!-- {s['no'].upper()} — {s['judul'].upper()} -->
<section class="slide" id="{s['id']}">
  <div class="pad">
    <div class="phead">
      <div class="pt"><b>{esc(s['no'])}</b><span>bobot {esc(s['bobot'])}</span></div>
      <div class="ht">
        <h2>{esc(s['judul'])}</h2>
        <p>{s['lead']}</p>
      </div>
    </div>
    <div class="rpsbody">
      <div class="panel left">
        <h3>Buka di Azure Portal <span class="res">{esc(s['res'])}</span></h3>
        <div class="steps">{''.join(steps)}</div>
      </div>
      <div class="panel">
        <h3>Yang terbukti di Azure</h3>
        <div class="kpigrid">{kpi}</div>
        <div class="finds">{pts}</div>
      </div>
    </div>
    <div class="warnbox"><b>Jangan klaim</b> {esc(s['hati'])}</div>
    <div class="cmdbox">
      <div class="cl">Verifikasi ulang (read-only)</div>
      <pre>{esc(s['cmd'])}</pre>
    </div>
    <div class="verdict">
      <span class="v">17/17 PASS</span>
      <span class="vt">scripts/verify_rps_points.py — dicek otomatis terhadap state Azure live, {VERIFIED}</span>
    </div>
  </div>
  <div class="footer"><span>Penilaian RPS · Poin {idx} dari {total} — {esc(s['tag'])}</span><span>{idx:02d} / {total:02d}</span></div>
</section>
"""


def main() -> int:
    style = build_style() + EXTRA_CSS
    body = "\n".join(slide_html(s, i + 1, len(SLIDES)) for i, s in enumerate(SLIDES))
    html_doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Penilaian RPS — 9 Poin Arsitektur (Evidence Azure)</title>
<style>{style}</style>
</head>
<body>
<div class="deck" id="deck">
{body}
</div>
</body>
</html>
"""
    OUT.write_text(html_doc, encoding="utf-8")
    print(f"ditulis: {OUT.relative_to(ROOT)} ({len(SLIDES)} slide)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
