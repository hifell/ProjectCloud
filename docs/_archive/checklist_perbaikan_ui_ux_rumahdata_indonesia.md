# Panduan Perbaikan UI/UX & Copywriting: RumahData Indonesia
**Tujuan:** Menghilangkan kesan *template* buatan AI (*AI slop*), menghadirkan nuansa jurnalisme data/layanan publik yang manusiawi, serta membuat antarmuka nyaman dibaca dan mudah dipahami oleh pengguna berusia 50+ (orang tua).

---

## 1. Sistem Desain Global (Warna, Font & Tata Letak)

### A. Palet Warna (Dari "SaaS Dingin" ke "Kertas Hangat & Editorial")
Latar putih bersih (`#FFFFFF`) dengan biru *navy* pekat membuat mata orang tua cepat silau dan terasa seperti aplikasi AI generik. Ubah ke nuansa kertas hangat dan warna bumi/arsitektur:

- [ ] **Latar Belakang Utama (`body`):** Ubah dari `#FFFFFF` / `#F8FAFC` menjadi **Krem Kertas Hangat (`#FAF8F5`)**.
- [ ] **Latar Kartu (`card`):** Gunakan **Putih Gading (`#FFFFFF`)** dengan garis tepi hangat **`#E6E1D6`** (hapus bayangan *drop-shadow* tebal).
- [ ] **Warna Utama (Header, Tombol Aktif, Grafik Utama):** Ubah dari biru navy (`#0F1E54`) menjadi **Hijau Hutan Tua (`#1B4332`)** atau **Biru Laut Dalam (`#163A4A`)**.
- [ ] **Warna Aksen / Peringatan:** Ubah dari oranye menyala/kuning neon menjadi **Terakota / Bata (`#C85A32`)**.
- [ ] **Warna Teks Utama:** Ubah dari hitam tajam (`#0F172A`) menjadi **Arang Hangat (`#23211E`)**.
- [ ] **Warna Teks Sekunder / Keterangan:** Ubah dari abu-abu pucat (`#64748B`) menjadi **Cokelat Abu Tua (`#57534E`)** agar kontrasnya tetap terbaca oleh mata lansia.

### B. Tipografi & Keterbacaan (Ramah Lansia)
- [ ] **Gunakan Font Serif untuk Judul Utama (`h1`, `h2`):** Pakai *Lora*, *Merriweather*, atau *Newsreader* untuk judul besar agar terkesan seperti portal berita/riset tepercaya.
- [ ] **Gunakan Font Sans-Serif untuk Isi & Angka:** Pakai *Plus Jakarta Sans* atau *Inter* dengan fitur `tabular-nums` agar deretan angka sejajar rapi.
- [ ] **Naikkan Ukuran Font Minimum:** Hapus semua ukuran teks `12px` (`text-xs`). Jadikan **`14px`–`15px` (`text-sm`/`text-base`)** sebagai ukuran terkecil di seluruh website.
- [ ] **Sederhanakan Navigasi Atas:** Hapus teks kecil di bawah menu utama (*"Gambaran umum"*, *"Tren & ramalan AI"*, *"38 prov & 514 kab/kota"*). Cukup tampilkan 1 label utama yang besar dan jelas per tab.

### C. Aturan Tata Letak & Bahasa (*Anti-AI Copywriting*)
- [ ] **Kurangi "Kotak di Dalam Kotak" (*Card-in-Card*):** Hindari membungkus kotak penjelasan berwarna di dalam kartu putih yang sudah berbingkai. Gunakan batas kiri tipis (`border-l-4`) atau spasi kosong (`padding`) yang lega.
- [ ] **Hapus Ikon Kilau (`✨`) dan Tanda Pisah Panjang (`—`):** Ganti tanda `—` dengan koma, titik, atau tanda hubung biasa (`-`).
- [ ] **Hapus Label Meta Robotik:** Ganti frasa seperti *"Cara Membaca Grafik Ini:"*, *"Penting (Kejujuran Data):"*, dan *"tidak ada angka nol tebakan di sini"* dengan bahasa yang lebih alami (*"Catatan:"* atau *"Perlu diketahui:"*).

---

## 2. Daftar Perbaikan Per Halaman (Berdasarkan Tangkapan Layar)

### Halaman 1: Ringkasan (Hero, Grafik Nasional & 3 Fakta Menarik)
* **Hero Banner:**
  - [ ] Hapus ikon `✨` pada lencana atas dan ubah teks menjadi: `Sumber resmi: Bank Indonesia, BPS, dan BP Tapera`.
  - [ ] Ubah judul *"Pahami Harga Rumah & Kondisi Hunian Indonesia dalam Hitungan Detik"* menjadi lebih lugas: **`Cek Harga Rumah dan Kondisi Hunian di Provinsimu`**.
  - [ ] Ganti lencana merah muda *"Perlu Perhatian Ganda"* menjadi teks biasa yang jelas, misalnya: `Status: Butuh bantuan beli rumah & renovasi`.
* **Grafik "Perjalanan Harga Rumah Baru (2019–2026)":**
  - [ ] Ganti angka sumbu Y (`99`, `103`, `107`, `111`, `115`) dengan label yang mudah dipahami orang awam, atau tambahkan keterangan di sumbu: **`+14% dari 2018`** daripada sekadar angka indeks `114`.
  - [ ] Tampilkan angka persentase kenaikan langsung di ujung kanan setiap garis (misal: `Rumah Kecil (+14,1%)`) agar orang tua tidak perlu menebak posisi garis terhadap sumbu kiri.
* **Bagian "3 Fakta Menarik":**
  - [ ] Ubah label kecil berwarna-warni di atas kartu (*"1 • KOTA LUAR JAWA MEMIMPIN"*) menjadi label kategori sederhana yang seragam, dan perbesar teks isi kartu dari abu-abu tipis menjadi warna arang (`#23211E`).

---

### Halaman 2: Harga & Perkiraan (Grafik Kota, Simulasi & Grafik 17 Kota)
* **Prioritas Tata Letak (Tukar Posisi):**
  - [ ] Pindahkan **Kalkulator Simulasi Rupiah** (`Rp 300 juta → ~Rp 334 juta`) ke posisi paling atas/kiri sebagai fokus utama. Orang tua jauh lebih paham nominal Rupiah daripada angka Indeks BI (`110,31`).
  - [ ] Jadikan **Slider Harga Rumah 2018** lebih besar dengan tombol preset sekali klik (misal tombol: `Rp 200 Juta`, `Rp 350 Juta`, `Rp 500 Juta`, `Rp 1 Miliar`) karena menggeser *slider* kecil cukup sulit bagi jari orang tua.
* **Grafik "Perbandingan 17 Kota Besar Indonesia":**
  - [ ] Ganti warna biru muda cerah (`#60A5FA`) menjadi warna yang lebih tenang (`#4A7C59` atau `#52796F`), dengan kota yang sedang dipilih berwarna **Terakota (`#C85A32`)**.
  - [ ] **Sembunyikan/Hapus Batang Kuning Anomali (Samarinda) atau Beri Keterangan Langsung:** Jangan membuat orang tua bingung kenapa Samarinda tiba-tiba berwarna kuning sendiri hanya karena catatan teknis tahun patokan BI. Cukup beri tanda bintang (`Samarinda*`) dengan catatan kaki kecil.
  - [ ] Tampilkan angka kenaikan (`+22,4%`) langsung di ujung kanan setiap batang grafik agar tidak perlu mengira-ngira ke garis bawah.
* **Bagian Bawah (Detail Teknis Model AI & Walk-Forward Retraining):**
  - [ ] **Sembunyikan secara penuh dari tampilan warga umum.** Kartu *"Bukti Walk-Forward Retraining Multi-Siklus"* dan pesan galat JSON (`data/ml/retraining_cycles/cycles_summary.json`) sangat membingungkan orang tua dan merusak kesan profesional. Pindahkan seluruh info teknis ini ke halaman terpisah bernama **"Metodologi & Teknis"** di bagian *footer* paling bawah.

---

### Halaman 3: Kondisi Daerah (4 Kelompok Provinsi & Grafik Batang)
* **Peta 4 Kelompok Prioritas 38 Provinsi:**
  - [ ] Kurangi warna latar pastel yang berbeda-beda pada 4 kotak filter atas (merah muda, kuning, biru, hijau) karena membuat layar terlihat ramai seperti aplikasi anak-anak. Gunakan latar putih bersih dengan garis atas/kiri berwarna lembut sebagai pembeda.
  - [ ] Pada kartu masing-masing provinsi (*Papua Pegunungan*, *Jawa Barat*, dll.), hilangkan kotak abu-abu di dalam kartu yang membungkus *"Belum Punya Rumah"* dan *"Rumah Belum Layak"*. Cukup pisahkan keduanya dengan garis vertikal tipis di tengah.
  - [ ] Perbesar angka jumlah keluarga (*"2,03 juta keluarga"*, *"4,53 juta keluarga"*) karena saat ini warnanya terlalu pudar dan kecil.
* **Grafik "12 Provinsi Teratas":**
  - [ ] Hapus gradasi warna batang dari cokelat ke kuning muda (batang kuning di bawah sulit terbaca di layar cerah). Gunakan **satu warna solid (`#C85A32`)** untuk semua batang grafik.
  - [ ] Sederhanakan label tab dari `Persentase (%) — Seberapa Parah` menjadi **`Menurut Persentase (%)`** dan **`Menurut Jumlah Keluarga`**.

---

### Halaman 4: Cari Perumahan (Grafik Tapera & Daftar Proyek)
* **Grafik "12 Provinsi dengan Proyek Tapera Terbanyak":**
  - [ ] Pada legenda grafik, ganti istilah `Data Baru (≤ 1 Tahun)` dan `Data Lama (> 1 Tahun)` menjadi bahasa sehari-hari: **`Diperbarui Setahun Terakhir`** dan **`Data Lama (Perlu Cek Ulang)`**.
  - [ ] Tambahkan angka total atau persentase di ujung batang agar pembaca langsung tahu proporsinya tanpa menghitung skala bawah (`0`, `1500`, `3000`).
* **Peringatan & Filter Pencarian:**
  - [ ] Pertahankan kotak peringatan kuning lembut di atas filter karena isinya sangat membantu melindungi orang tua dari info proyek lama, namun persingkat teksnya menjadi 2 kalimat padat.
* **Kartu Daftar Proyek Perumahan:**
  - [ ] Rapikan penulisan nama pengembang dan tanggal dari data mentah sistem:
    * Ubah `Jo Pt. Star Nusa Prima` $\rightarrow$ **`PT Star Nusa Prima`**.
    * Ubah `Update: 2026-11 (0 bln lalu)` $\rightarrow$ **`Diperbarui Nov 2026`**.
  - [ ] Naikkan kontras warna teks alamat kecamatan/kabupaten agar mudah dibaca tanpa harus menyipitkan mata.

---

## 3. Urutan Eksekusi Cepat (Quick Wins)
Jika ingin mengerjakan secara bertahap, lakukan urutan berikut:
1. **Hapus kartu teknis AI/JSON** di bagian bawah halaman *Harga & Perkiraan* (pindahkan ke *footer*).
2. **Ganti palet warna global** ke krem hangat (`#FAF8F5`) dan hijau tua (`#1B4332`).
3. **Naikkan ukuran font** alamat, legenda grafik, dan keterangan kartu ke minimal `14px` dengan warna teks lebih gelap (`#57534E`).
4. **Tukar posisi Simulasi Rupiah** ke bagian atas halaman *Harga & Perkiraan*.
5. **Bersihkan teks** dari ikon `✨`, tanda `—`, dan format tanggal/nama PT yang masih mentah.