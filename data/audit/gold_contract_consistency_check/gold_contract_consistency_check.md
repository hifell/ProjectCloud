# Cross-Document Consistency Check — Gold Design (2026-11-18)

Total: 23 check | PASS: 23 | FAIL: 0

| ID | Status | Pemeriksaan | Detail |
|---|---|---|---|
| C-01 | **PASS** | Tidak ada karakter CJK di dokumen Gold | 0 kemunculan |
| C-02 | **PASS** | Cakupan anomali 16 baris disebut di 4 dokumen inti | ok |
| C-03 | **PASS** | Tidak ada sisa '8 baris anomali' | 0 kemunculan |
| C-04 | **PASS** | Kedua tipe pertumbuhan (qoq & yoy) disebut di 4 dokumen inti | ok |
| C-05 | **PASS** | Aturan validator mencakup qoq dan yoy (quality rules + implementation plan) | V-96 / T-PG-14 |
| C-06 | **PASS** | Ambang deteksi 0,05 poin persen di 4 dokumen inti | ok |
| C-07 | **PASS** | Nama flag anomali kanonik `anomaly_rebase_2002_2018` | kanonik di 4 dokumen inti |
| C-08 | **PASS** | Angka `event_id` 274.822 distinct / 274.825 baris konsisten di 4 dokumen inti | ok |
| C-09 | **PASS** | Surrogate PK `supply_event_key` disebut di 4 dokumen inti | ok |
| C-10 | **PASS** | `duplicate_class` disebut di 4 dokumen inti | ok |
| C-11 | **PASS** | Quality rules melarang penghapusan/penyatuan baris event dobel tanpa bukti | V-94 / V-98 |
| C-12 | **PASS** | Angka 33.870 dan 34.470 konsisten di 4 dokumen inti | ok |
| C-13 | **PASS** | 33.870 tidak disebut 'jumlah proyek unik' (kecuali pada larangan eksplisit) | 0 pelanggaran |
| C-14 | **PASS** | Kalimat coverage_note terkunci ada di kontrak + rencana + tinjauan | dokumen: gold_data_contracts.md, gold_decision_freeze.md, gold_human_decision_review.md, gold_implementation_plan.md, gold_layer_design.md, gold_open_decisions.md, gold_quality_rules.md |
| C-15 | **PASS** | Pemisahan ledger 2.224 vs tabel Silver 2.212 di 4 dokumen inti | ok |
| C-16 | **PASS** | D1: `join_eligible` dan 26 entri Papua (D1-e) di 4 dokumen inti | ok |
| C-17 | **PASS** | Item terbuka D1-e terdaftar di dokumen kunci | dokumen: gold_data_contracts.md, gold_decision_freeze.md, gold_human_decision_review.md, gold_implementation_plan.md, gold_join_matrix.md, gold_layer_design.md, gold_open_decisions.md, gold_quality_rules.md |
| C-18 | **PASS** | Item terbuka D3-f & D3-g terdaftar | D3-f: gold_data_contracts.md, gold_decision_freeze.md, gold_human_decision_review.md, gold_implementation_plan.md, gold_layer_design.md, gold_open_decisions.md, gold_quality_rules.md \| D3-g: gold_data_contracts.md, gold_decision_freeze.md, gold_human_decision_review.md, gold_implementation_plan.md, gold_open_decisions.md, gold_quality_rules.md |
| C-19 | **PASS** | D1–D4 tidak berstatus APPROVED di dokumen mana pun | 0 pelanggaran |
| C-20 | **PASS** | Aturan V-93 … V-99 terdefinisi di quality rules | ok |
| C-21 | **PASS** | Dokumen inti merujuk dokumen tinjauan manusia | dokumen: gold_data_contracts.md, gold_decision_freeze.md, gold_implementation_plan.md, gold_join_matrix.md, gold_layer_design.md, gold_open_decisions.md, gold_quality_rules.md |
| C-22 | **PASS** | Angka 21/36/72 dipakai pada level yang benar | 0 pelanggaran |
| C-23 | **PASS** | Tidak ada klaim tabel Gold sudah dibuat | 0 pelanggaran |
