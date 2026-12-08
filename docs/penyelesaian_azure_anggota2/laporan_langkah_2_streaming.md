# Laporan Langkah 2: Streaming / Near Real-Time (Event Hubs + Stream Analytics)

**Tanggal:** 8 Desember 2026  
**Target Rubrik:** Aspek 2 (Streaming Ingestion) & Aspek 4 (*Streaming / Near Real-Time*)  
**Resource Group:** `rg-projectcloud` (`francecentral`)

---

## 1. Tujuan
Membangun pipeline *near real-time streaming* di Azure yang mengolah event data perumahan menggunakan semantik **event-time**, *watermark / late-arrival handling*, dan *tumbling window*, lalu menyimpannya ke ADLS Gen2 (`stgprojectcloud`).

---

## 2. Komponen yang Dibangun

### A. Azure Resources (`rg-projectcloud`)
1. **Azure Event Hubs:**
   * Namespace: `ehns-ihmi-projectcloud` (Tier `Basic`, 1 TU, TLS 1.2)
   * Event Hub: `eh-housing-events` (2 partisi, retensi 1 hari)
2. **Azure Stream Analytics (`asa-ihmi-stream`):**
   * SKU `Standard` (1 Streaming Unit), *System-assigned Managed Identity* aktif.
   * **Input:** `eh-housing-events` (JSON UTF-8).
   * **Output:** `adls-bronze-stream` → `stgprojectcloud`, container `bronze`, path `stream_agg/{date}/{time}` (JSON *LineSeparated*).
   * **Kebijakan Watermark / Late-Arrival:** `eventsOutOfOrderPolicy = Adjust`, `eventsOutOfOrderMaxDelayInSeconds = 60`, `eventsLateArrivalMaxDelayInSeconds = 60`.

### B. Kode di Repository
* [streaming/asa_query.sql](file:///d:/Semester%205/TCBA/ProjectCloud/streaming/asa_query.sql): Query ASA menggunakan `TIMESTAMP BY event_time` dan `TumblingWindow(minute, 1)`.
* [streaming/asa_deploy.json](file:///d:/Semester%205/TCBA/ProjectCloud/streaming/asa_deploy.json): Template ARM untuk provisioning `asa-ihmi-stream`.
* [streaming/producer_events.py](file:///d:/Semester%205/TCBA/ProjectCloud/streaming/producer_events.py): Producer HTTPS REST yang mengirim 6 event simulasi (termasuk 1 *late-arrival event* yang `event_time`-nya mundur 30 detik dari waktu pengiriman).

---

## 3. Hasil Pengujian & Verifikasi
1. **Pengiriman Event (`producer_events.py`):** 6 event terkirim ke `eh-housing-events` dengan status `HTTP 201`:
   * 5 event (`DKI Jakarta`, `Jawa Barat`, `Kepulauan Riau`, `Jawa Timur`) dengan `event_time = 2026-12-08T09:01:20+00:00`.
   * 1 *late-arrival event* (`Jawa Barat`, `Tipe_36`) dikirim paling akhir tetapi memiliki `event_time = 2026-12-08T09:00:50+00:00`.
2. **Output di ADLS (`stgprojectcloud/bronze`):**
   * File hasil terbentuk: `stream_agg/2026/12/08/09/0_2ab8c34083de494a9bddcf3e2afab0b5_1.json` (1.798 bytes).
   * Terverifikasi 2 window terpisah sesuai **event-time** (bukan *processing-time*):
     * *Late-arrival event* (`09:00:50Z`) masuk ke window `window_end_event_time = 2026-12-08T09:01:00Z`.
     * 5 event lainnya (`09:01:20Z`) masuk ke window `window_end_event_time = 2026-12-08T09:02:00Z`.
3. **Kontrol Biaya:** Setelah output terverifikasi, job `asa-ihmi-stream` langsung di-**Stop** agar tidak memakan kredit.
