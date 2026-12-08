# Deck Penilaian RPS — 9 Poin

Deck khusus untuk penilaian **RPS TCBA Esign Valid.pdf** Bagian C.2 (9 aspek
penilaian, bobot 20/15/10/10/10/5/10/10/5). Satu slide per poin.

Deck ini **bukan** pengganti deck presentasi tim 16 slide
(`deck.html`) — inideck bukti per-aspek rubrik: satu slide = satu poin penilaian.

## Isi

| File | Isi |
|---|---|
| `deck_rps_9.html` | Deck HTML, 9 slide, 1280x720 |
| `slides_rps/slide-NN-poinN-<slug>.png` | PNG 2560x1440 (2x) |
| `slides_rps/manifest.json` | Daftar file + ukuran |
| `../PANDUAN_TAMPIL_PER_POIN.md` | Panduan lengkap: langkah klik + perintah CLI per poin |

## Struktur tiap slide

1. **Badge** — nomor poin + bobot
2. **Panel kiri "Buka di Azure Portal"** — 5 langkah klik + resource name
3. **Panel kanan "Yang terbukti di Azure"** — 5 angka kunci + daftar bukti
4. **Kotak kuning "Jangan klaim"** — klaim yang salah kalau ditulis di slide
5. **Kotak "Verifikasi ulang (read-only)"** — perintah CLI untuk cek ulang
6. **Baris hijau 17/17 PASS** — hasil `scripts/verify_rps_points.py`

## Regenerasi

```bash
python3 scripts/build_deck_rps.py        # deck_rps_9.html dari data di skrip
python3 scripts/render_deck_rps_png.py   # PNG + cek overflow per slide
```

Generator ini memakai style CSS deck tim (`docs/penyajian_tim/deck.html`)
supaya konsisten. `render_deck_rps_png.py` keluar dengan exit code 1 kalau ada
slide yang kontennya menabrak footer.

## Verifikasi angka

Semua angka di slide berasal dari `scripts/verify_rps_points.py`, yang membaca
state Azure live secara read-only:

```bash
python3 scripts/verify_rps_points.py
# TOTAL 17 | PASS 17 | FAIL 0
```

Kalau angka di slide berbeda dengan output skrip, **yang benar output skrip** —
 regenerate ulang deck setelah confirm ke live Azure.

## Aturan isi slide

Slide ini sengaja memuat hal yang **tidak boleh** diklaim, supaya presenter
nggak salah besar. Empat jebakan yang paling rawan:

1. Model terdaftar di **Azure ML Model Registry**, bukan MLflow Model Registry
   (Synapse Spark tidak punya MLflow tracking server).
2. Streaming: **exactly-once Event Hubs + Delta merge idempotent**, bukan
   "exactly-once streaming".
3. Budget **50 EUR**, spend aktual 19,04 EUR, forecast 62,64 EUR — jangan tulis
   "biaya di bawah budget".
4. Jumlah test **72**, bukan 45 atau 69.

## Slide mana untuk apa

Poin 1 (arsitektur) cocok jadi pembuka. Poin 9 (dokumentasi) cocok jadi penutup
karena memuat reproducibility. Poin 5 (ML) biasanya paling menarik buat
dosen — siapkan demo live `https://func-ihmi.azurewebsites.net/` sebagai
cadangan kalau slide kurang meyakinkan.
