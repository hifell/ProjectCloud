# IHMI Frontend — Indonesia Housing Market Intelligence Dashboard

Aplikasi frontend interaktif untuk **Anggota 2 (Data Analyst & Frontend Developer)** menggunakan
**React 18 + TypeScript + Vite 6 + Tailwind CSS v4 + Recharts**.

## Menjalankan Secara Lokal

### 1. Jalankan API Data Gold — Anggota 1 (Terminal 1)
```powershell
& "D:\anaconda3\python.exe" scripts\gold_api.py --serve --port 8080
```

### 2. Jalankan API Prediksi IHPR — Anggota 3 (Terminal 2, pada branch integrasi)
```powershell
& "D:\anaconda3\python.exe" -m prediction_api.app --host 127.0.0.1 --port 8081
```

### 3. Jalankan Frontend Dev Server (Terminal 3)
```powershell
cd frontend
npm install
npm run dev
```

Buka `http://localhost:5173`.
Vite otomatis mem-proxy `/api-gold/*` → `http://127.0.0.1:8080` dan `/api-predict/*` → `http://127.0.0.1:8081` sehingga bebas kendala CORS di lokal.

> **Mode Fallback Otomatis:** Jika salah satu atau kedua server API lokal sedang tidak berjalan,
> dashboard tetap dapat dibuka menggunakan snapshot Gold (`/data/dashboard_aggregates.json`) dan
> pratinjau kontrak ML yang sinkron dengan `prediction_api/schemas.py`.

## Konfigurasi Environment (`.env`)

Salin `.env.example` menjadi `.env` saat menghubungkan ke Azure Functions:

```env
VITE_DATA_API_URL=https://<gold-data-func>.azurewebsites.net
VITE_PREDICT_API_URL=https://<ihpr-predict-func>.azurewebsites.net
```

## Build Produksi

```powershell
cd frontend
npm run build
```

Output build berada di `frontend/dist/` (termasuk `staticwebapp.config.json`). Berkas itu
dilayani sebagai statis dari Azure Functions yang sama dengan Gold API dan Prediction API,
jadi satu origin dan tanpa CORS.
