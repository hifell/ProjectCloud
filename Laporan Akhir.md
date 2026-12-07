**PropTech Analytics**  
**Sistem Rekomendasi Investasi Properti**  
**Teknologi Cloud untuk Big Data dan Data Analitik**

**Disusun Oleh :**

Talitha Sukma Mahardika (L0224037)

Thufail Syarif Al Wafi (L0224038)

Gloria Dana Praisylia (L0224043)

**PROGRAM STUDI S1 SAINS DATA**

**FAKULTAS TEKNOLOGI INFORMASI DAN SAINS DATA**

**UNIVERSITAS SEBELAS MARET**

**2026**

DAFTAR ISI

[**BAB I  Pendahuluan	3**](#bab-i-pendahuluan)

[1\. Latar Belakang	3](#latar-belakang)

[2\. Urgensi	3](#urgensi)

[3\. Kesenjangan (Gap)	4](#kesenjangan-\(gap\))

[4\. Research Question (RQ)	4](#research-question-\(rq\))

[5\. Keselarasan	4](#keselarasan)

[**BAB II Tinjauan Pustaka	5**](#bab-ii-tinjauan-pustaka)

[2\.1 Pasar Perumahan dan Indikator Pasar Perumahan	5](#2-1-pasar-perumahan-dan-indikator-pasar-perumahan)

[2\.2 Integrasi Data dan Data Engineering	6](#2-2-integrasi-data-dan-data-engineering)

[2\.3 Data Lakehouse Architecture	7](#2-3-data-lakehouse-architecture)

[2\.4 Teknologi Pengolahan dan Penyajian Data	8](#2-4-teknologi-pengolahan-dan-penyajian-data)

[2\.5 Evaluasi Kualitas Data dan Sistem	9](#2-5-evaluasi-kualitas-data-dan-sistem)

[2\.6 Keamanan dan Tata Kelola Data	10](#2-6-keamanan-dan-tata-kelola-data)

[2\.7 CI/CD dan Otomatisasi Pipeline	10](#2-7-cicd-dan-otomatisasi-pipeline)

[2\.8 Optimasi Biaya dan Sumber Daya Cloud	10](#2-8-optimasi-biaya-dan-sumber-daya-cloud)

[2\.9 Sintesis Tinjauan Pustaka dan Keterkaitannya dengan Research Question	11](#2-9-sintesis-tinjauan-pustaka-dan-keterkaitannya-dengan-research-question)

[2\.9\.1 Relevansi dan Kekinian Sumber	11](#2-9-1-relevansi-dan-kekinian-sumber)

[2\.10 Kedalaman Sintesis	12](#2-10-kedalaman-sintesis)

[2\.11 Keterkaitan dengan Gap dan Research Question	12](#2-11-keterkaitan-dengan-gap-dan-research-question)

[**BAB III Metodologi	6**](#bab-iii-metodologi)

[1\. Arsitektur Modul	6](#arsitektur-modul)

[2\. Alur dan Penjelasan Tiap Langkah	6](#alur-dan-penjelasan-tiap-langkah)

[3\. Data	6](#data)

[4\. Metode	6](#metode)

[5\. Konfigurasi/Variabel/Parameter	6](#konfigurasi/variabel/parameter)

[**Bab IV Hasil dan Analisis	7**](#bab-iv-hasil-dan-analisis)

[1\. Penyajian Hasil	7](#penyajian-hasil)

[2\. Penjelasan RQ Terjawab	7](#penjelasan-rq-terjawab)

[3\. Analisis Hasil (Insight)	7](#analisis-hasil-\(insight\))

[**BAB V Kesimpulan dan Saran	8**](#bab-v-kesimpulan-dan-saran)

[5\.1 Kesimpulan	8](#5-1-kesimpulan)

[1\. RQ1 - Data Engineering dan Pengelolaan Data	8](#5-1-1-rq1)

[2\. RQ2 - Analisis Indikator Pasar Perumahan	8](#5-1-2-rq2)

[3\. RQ3 - Integrasi dan Penyajian Informasi Analitik	8](#5-1-3-rq3)

[5\.2 Limitasi dan Saran Pengembangan	8](#5-2-limitasi-dan-saran-pengembangan)

[1\. Limitasi	8](#5-2-1-limitasi)

[2\. Saran Pengembangan	8](#5-2-2-saran-pengembangan)

[**Referensi	9**](#referensi)

[**Lampiran	9**](#lampiran)

[**Lampiran	9**](#lampiran)

# BAB I  Pendahuluan {#bab-i-pendahuluan}

1. ## Latar Belakang {#latar-belakang}

   Pasar perumahan berkaitan langsung dengan pemenuhan kebutuhan tempat tinggal masyarakat dan aktivitas ekonomi di sektor properti. Perkembangannya dapat diamati melalui kelompok indikator seperti perubahan harga properti residensial, kondisi kepemilikan dan kelayakan hunian, kebutuhan rumah masyarakat, serta perkembangan proyek perumahan. Informasi itu dipakai masyarakat yang sedang mempertimbangkan kebutuhan hunian, pengembang yang menyusun strategi bisnis, sampai pemerintah dan peneliti yang perlu memahami kondisi sektor perumahan.

   Informasi pasar perumahan Indonesia tersebar di beberapa lembaga, dan tiap lembaga punya karakteristik data sendiri. Bank Indonesia melalui Survei Harga Properti Residensial (SHPR) mempublikasikan perkembangan harga properti residensial lewat Indeks Harga Properti Residensial (IHPR). BPS menyediakan data kondisi perumahan dan karakteristik sosial ekonomi masyarakat. BP Tapera mengelola data proyek perumahan. Ketiganya memberi sudut pandang berbeda atas pasar perumahan, dan menggabungkan ketiganya membuka peluang untuk membaca pasar dari beberapa sisi sekaligus.

   Data dari lembaga yang berbeda itu tidak seragam dalam struktur, format, cakupan wilayah, maupun periode pengamatan, sehingga tidak bisa langsung digabung dan dianalisis bersamaan. Harga properti disajikan dalam bentuk indeks, sedangkan data kondisi perumahan dan kebutuhan hunian memakai satuan serta definisi yang tidak sama. Penamaan wilayah dan kode administrasi juga berbeda antarlembaga. Karena itu, tahap pengolahan dibutuhkan untuk menyelaraskan struktur, menjaga konsistensi informasi, dan memastikan hubungan antardata tetap tepat.

   IHPR dari Bank Indonesia menjadi indikator utama untuk mengamati pergerakan harga properti residensial. Indeks ini menunjukkan perubahan harga properti dari waktu ke waktu sesuai cakupan surveinya, sehingga tren harga bisa diamati menurut periode, wilayah, dan tipe rumah yang tersedia dalam data. IHPR adalah indeks, bukan harga nominal sebuah rumah dalam rupiah, dan pembacaannya perlu disesuaikan dengan karakteristik serta cakupan datanya.

   Kondisi pasar juga perlu dibaca lewat kebutuhan dan kondisi hunian masyarakat. Data *housing backlog* dan kondisi perumahan menunjukkan sejauh mana kebutuhan tempat tinggal belum terpenuhi. Data proyek perumahan melengkapi gambaran itu sebagai konteks persebaran dan perkembangan proyek yang tercatat. Tiap indikator punya definisi, satuan, dan keterbatasan sendiri, sehingga tidak bisa diperlakukan sebagai ukuran yang setara. Penggabungan informasi harus menghormati makna tiap sumber supaya tidak lahir kesimpulan keliru.

   Masalah berikutnya ada di lingkup proyek ini: belum ada pengolahan data terintegrasi dalam satu alur kerja analitik. Data dari tiap sumber perlu melewati akuisisi, penyimpanan, pembersihan, validasi, standardisasi, dan transformasi sebelum masuk analisis. Bila tiap tahapan dijalankan terpisah tanpa pengelolaan konsisten, pembaruan data dan penelusuran asal informasi makin sulit, dan kualitas hasil analisis ikut menurun, terutama pada data yang berbeda struktur dan karakteristik.

   Pendekatan yang dipakai untuk menutup celah tersebut adalah arsitektur *Data Lakehouse* dengan pola *Medallion Architecture*, yang membagi pengelolaan data ke tiga lapisan. Bronze menyimpan hasil akuisisi apa adanya. Silver membersihkan, memvalidasi, dan menstandardkan data. Gold menyajikan data yang sudah diolah dan ditata untuk analisis. Pembagian ini membuat pengolahan berjalan bertahap dan penelusuran transformasi dari sumber sampai hasil akhir tetap jelas.

   Berdasarkan kebutuhan tersebut, proyek ini membangun **Housing Market Intelligence**, platform analitik pasar perumahan Indonesia yang menyatukan pengelolaan data lintas sumber ke dalam satu alur berbasis Data Engineering dan Lakehouse. Hasil pengolahan disusun menjadi keluaran analitik: perkembangan indeks harga properti residensial, pertumbuhan indeks menurut periode dan wilayah, informasi *housing backlog*, kondisi perumahan, konteks sosial ekonomi, serta informasi proyek perumahan. Semua keluaran tersedia lewat API untuk membangun dashboard interaktif.

   Platform ini memberi pengguna gambaran pasar yang lebih terintegrasi dan mudah ditelusuri. Masyarakat memakainya untuk memahami kondisi pasar, pengembang memakainya sebagai konteks karakteristik wilayah dan perkembangan pasar, sedangkan pemerintah dan peneliti memakainya sebagai bahan pendukung analisis. Cakupannya berhenti di sana. Platform tidak menentukan harga wajar tiap rumah dan tidak memberi rekomendasi investasi, melainkan menyediakan landasan data untuk memahami dinamika pasar perumahan Indonesia.

2. ## Urgensi {#urgensi}

   Rancangan Housing Market Intelligence berangkat dari kebutuhan mengolah informasi pasar perumahan yang tersebar menjadi data yang terstruktur dan siap dianalisis. Urgensinya berdiri pada tiga aspek.

   1. **Kebutuhan informasi pasar perumahan yang terintegrasi**

      Informasi harga properti, kebutuhan hunian, kondisi perumahan, dan perkembangan proyek berada di sumber yang berbeda. Pengguna yang ingin membaca kondisi pasar secara menyeluruh harus mengakses dan membandingkan tiap sumber satu per satu, dan pekerjaan seperti itu jarang efektif. Diperlukan platform yang menyatukan indikator pasar perumahan agar informasi yang relevan bisa diakses lewat satu sistem.

   2. **Kebutuhan pengelolaan data yang konsisten dan terstruktur**

      Perbedaan format, struktur, periode, dan kode wilayah pada tiap sumber menyulitkan integrasi. Data harus melewati pembersihan, validasi, dan standardisasi agar bisa dipakai konsisten. Pengelolaan terstruktur juga menjaga kualitas data, menekan duplikasi, serta memperjelas pembaruan dan penelusuran asal data. Alur Data Engineering yang baik karena itu menjadi landasan analisis yang andal.

   3. **Kebutuhan analisis perkembangan pasar perumahan**

      Menyajikan data per sumber apa adanya belum cukup. Pengguna perlu melihat perubahan indikator dari waktu ke waktu dan membandingkan kondisi antarwilayah maupun tipe rumah. Analisis IHPR, pertumbuhan indeks, kebutuhan hunian, dan kondisi perumahan memberi konteks yang lebih utuh atas dinamika pasar. Diperlukan pengolahan yang menghasilkan keluaran analitik dan penyajian yang memudahkan eksplorasi serta perbandingan.

   Ketiga aspek tersebut menjadikan Housing Market Intelligence relevan sebagai jembatan antara integrasi data, pengelolaan yang konsisten, dan penyediaan informasi analitik pasar perumahan. Platform ini membuat akses data lebih mudah dan membantu pengguna membaca hubungan antarindikator yang menggambarkan pasar perumahan Indonesia.

3. ## Kesenjangan (Gap) {#kesenjangan-(gap)}

   Permasalahan dan urgensi di atas diarahkan ke tiga kesenjangan dalam pengelolaan dan pemanfaatan data pasar perumahan.

   1. **Kesenjangan integrasi informasi pasar perumahan**

      Pasar perumahan punya beberapa sumber data, dan tiap sumber punya fokus serta karakteristik sendiri: Bank Indonesia untuk pergerakan harga properti residensial, BPS untuk kondisi perumahan dan sosial ekonomi, BP Tapera untuk proyek perumahan. Perbedaan struktur dan karakteristik itu memaksa informasi melewati proses integrasi sebelum bisa dianalisis bersama. Proyek ini menutup kesenjangan dengan menghubungkan indikator tersebut ke dalam satu platform analitik, tanpa mengubah definisi dan karakteristik masing-masing indikator.

   2. **Kesenjangan dalam pengelolaan dan standardisasi data**

      Bermacam sumber data menuntut pengolahan yang konsisten dari akuisisi sampai terbentuknya data siap analisis. Perbedaan format, struktur, penamaan wilayah, kode administrasi, dan periode pengamatan menyulitkan penggabungan data. Tanpa validasi dan standardisasi yang memadai, integrasi berisiko menghasilkan ketidaksesuaian dan kesalahan interpretasi. Alur yang dipakai proyek ini adalah arsitektur *Data Lakehouse* dengan pendekatan Bronze, Silver, dan Gold, mulai dari hasil akuisisi sampai menjadi keluaran analitik, supaya tiap tahap transformasi berjalan terstruktur dan bisa ditelusuri.

   3. **Kesenjangan dalam penyajian informasi analitik yang terintegrasi**

      Data yang sudah terkumpul dan diolah belum memberi manfaat penuh selama masih berupa file atau tabel terpisah. Pengguna butuh cara memahami perkembangan indikator, membandingkan kondisi antarwilayah, dan melihat keterkaitan informasi harga dengan indikator kebutuhan dan kondisi perumahan. Penyajian terpisah menyulitkan pembacaan pasar secara menyeluruh. Proyek ini menutup kesenjangan dengan menyediakan data Gold lewat API sebagai penghubung hasil pengolahan ke aplikasi dashboard, yang menyajikan perkembangan indeks harga, pertumbuhan harga, kondisi perumahan, kebutuhan hunian, konteks sosial ekonomi, dan informasi proyek perumahan dalam satu platform analitik.

   Dari ketiga kesenjangan tersebut, Housing Market Intelligence dikembangkan sebagai platform yang menyatukan proses Data Engineering, pengelolaan data berbasis Lakehouse, dan penyajian analitik pasar perumahan. Fokusnya pada penyediaan data yang terstruktur dan konsisten untuk memahami kondisi serta dinamika pasar perumahan Indonesia.

4. ## Research Question (RQ) {#research-question-(rq)}

   Berdasarkan latar belakang, urgensi, dan kesenjangan yang telah diuraikan, proyek ini dirancang untuk menjawab tiga pertanyaan penelitian berikut.

   1. RQ1 – Data Engineering dan Pengelolaan Data

      Bagaimana merancang dan mengimplementasikan pipeline pengolahan data pasar perumahan dari berbagai sumber menggunakan arsitektur *Data Lakehouse* dengan pendekatan Bronze, Silver, dan Gold sehingga menghasilkan data yang terstruktur, tervalidasi, dan dapat digunakan kembali untuk analisis?

      Indikator evaluasi:

      * Keberhasilan proses akuisisi dan pemrosesan data dari sumber yang digunakan.
      * Konsistensi struktur dan hasil transformasi pada setiap lapisan data.
      * Keberhasilan proses validasi kualitas dan standardisasi data.
      * Kemampuan pipeline dijalankan kembali dengan hasil yang konsisten.
      * Ketersediaan dokumentasi dan penelusuran asal data.

   2. RQ2 – Analisis Indikator Pasar Perumahan

      Bagaimana karakteristik dan perkembangan indikator pasar perumahan Indonesia berdasarkan data indeks harga properti residensial, kebutuhan hunian, kondisi perumahan, serta informasi pendukung yang tersedia dalam data yang telah diintegrasikan?

      Indikator evaluasi:

      * Perkembangan IHPR berdasarkan periode pengamatan.
      * Perbandingan indeks harga berdasarkan wilayah dan tipe rumah sesuai cakupan data.
      * Perhitungan pertumbuhan indeks secara tahunan maupun triwulanan apabila data memungkinkan.
      * Penyajian informasi *housing backlog* dan kondisi perumahan sesuai definisi sumber.
      * Penyajian informasi proyek perumahan dan konteks sosial ekonomi dengan memperhatikan keterbatasan masing-masing data.

   3. RQ3 – Integrasi dan Penyajian Informasi Analitik

      Bagaimana hasil pengolahan dan analisis berbagai sumber data pasar perumahan dapat diintegrasikan melalui API dan disajikan dalam dashboard interaktif untuk mendukung eksplorasi serta perbandingan informasi oleh pengguna?

      Indikator evaluasi:

      * Keberhasilan penyediaan data Gold melalui API.
      * Kesesuaian hasil API dengan data hasil pengolahan pada lapisan Gold.
      * Ketersediaan fitur penyaringan dan perbandingan indikator berdasarkan dimensi data yang didukung.
      * Kemudahan pengguna dalam memahami informasi melalui visualisasi dashboard.
      * Kejelasan informasi mengenai definisi indikator, sumber data, dan keterbatasan analisis.

   Ketiga pertanyaan penelitian saling berkaitan dan mengikuti tahapan pengembangan platform. RQ1 membangun fondasi pengelolaan data, RQ2 memakai data yang sudah diolah untuk memahami dinamika pasar, RQ3 mengintegrasikan hasilnya menjadi informasi yang bisa diakses pengguna.

5. ## Keselarasan {#keselarasan}

   Pengembangan Housing Market Intelligence disusun sebagai rangkaian yang saling terhubung antara permasalahan, urgensi, kesenjangan, dan pertanyaan penelitian. Permasalahan yang diangkat adalah tersebarnya informasi pasar perumahan di berbagai sumber dengan karakteristik data berbeda, sehingga integrasi dan pengelolaan terstruktur menjadi kebutuhan.

   Urgensi proyek muncul dari kebutuhan akan informasi pasar perumahan yang lebih mudah diakses, konsisten, dan bisa dianalisis secara terpadu. Kebutuhan itu diterjemahkan menjadi tiga kesenjangan: integrasi informasi lintas sumber, standardisasi dan pengelolaan data, serta penyajian hasil analitik dalam satu platform.

   Ketiga kesenjangan menjadi dasar penyusunan Research Question. Pertanyaan pertama diarahkan pada pembangunan pipeline Data Engineering berbasis Lakehouse. Pertanyaan kedua diarahkan pada analisis indikator pasar perumahan dari data yang sudah terintegrasi. Pertanyaan ketiga diarahkan pada penyediaan hasil pengolahan melalui API dan penyajiannya dalam dashboard interaktif.

   Karena itu, setiap bagian BAB I punya keterkaitan langsung dengan tujuan proyek. Hasil yang diharapkan bukan rekomendasi investasi atau prediksi harga rumah individual, melainkan platform analitik yang menyediakan informasi pasar perumahan Indonesia secara terintegrasi, terstruktur, dan berguna sebagai bahan pendukung pemahaman serta pengambilan keputusan.

# BAB II Tinjauan Pustaka {#bab-ii-tinjauan-pustaka}

## 2.1 Pasar Perumahan dan Indikator Pasar Perumahan {#2-1-pasar-perumahan-dan-indikator-pasar-perumahan}

### 2.1.1 Pasar Perumahan

Pasar perumahan adalah bagian dari sektor properti yang menyangkut penyediaan, permintaan, dan pemanfaatan hunian oleh masyarakat. Perkembangan pasar ini dipengaruhi pertumbuhan ekonomi, jumlah penduduk, tingkat pendapatan, ketersediaan lahan, kebijakan pemerintah, serta aktivitas pembangunan perumahan. Interaksi seluruh faktor itu bergerak pada perubahan harga, kebutuhan hunian, dan perkembangan penyediaan rumah di suatu wilayah.

Satu indikator tidak cukup untuk membaca pasar. Perubahan harga properti menunjukkan dinamika nilai pasar, tetapi tidak memberi tahu sejauh mana kebutuhan hunian masyarakat sudah terpenuhi. Analisis pasar perumahan karena itu perlu menyandingkan indeks harga, kondisi perumahan, kebutuhan hunian, dan informasi perkembangan proyek.

Housing Market Intelligence membaca pasar lewat pendekatan analitik berbasis data. Pendekatan itu menyatukan sejumlah indikator dari sumber berbeda agar kondisi pasar teramati menurut dimensi waktu, wilayah, dan karakteristik data yang tersedia.

### 2.1.2 Indeks Harga Properti Residensial (IHPR)

Indeks Harga Properti Residensial (IHPR) menggambarkan perubahan harga properti residensial dari waktu ke waktu. Bank Indonesia mempublikasikannya melalui Survei Harga Properti Residensial (SHPR). Data itu dipakai untuk mengamati perkembangan harga menurut periode pengamatan, wilayah, dan tipe rumah yang tercakup dalam survei.

IHPR berbentuk indeks, jadi nilainya menunjukkan perubahan relatif harga terhadap periode atau tahun dasar yang dipakai. Nilai indeks tidak bisa dibaca sebagai harga nominal sebuah rumah dalam rupiah. Analisis IHPR lebih tepat diarahkan pada pengamatan tren, perbandingan antarperiode, serta perbedaan perkembangan indeks menurut wilayah dan tipe rumah.

Perubahan tahun dasar indeks perlu diperhatikan saat pengolahan. Seri indeks dengan tahun dasar berbeda tidak bisa langsung digabung tanpa harmonisasi, sebab perbandingan antarperiode akan menghasilkan interpretasi keliru.

Pertumbuhan indeks membuka jalan untuk membaca arah harga. Pertumbuhan tahunan (*year-on-year*, YoY) membandingkan nilai indeks suatu periode dengan periode yang sama pada tahun sebelumnya. Pertumbuhan triwulanan (*quarter-on-quarter*, QoQ) membandingkan nilai indeks suatu triwulan dengan triwulan sebelumnya.

Rumus pertumbuhan:

**Pertumbuhan YoY**

    Growth_YoY = ((IHPR_t - IHPR_t-4) / IHPR_t-4) x 100%

**Pertumbuhan QoQ**

    Growth_QoQ = ((IHPR_t - IHPR_t-1) / IHPR_t-1) x 100%

Keterangan:

- IHPR_t: nilai indeks pada periode berjalan.
- IHPR_t-4: nilai indeks pada periode yang sama satu tahun sebelumnya, untuk data triwulanan.
- IHPR_t-1: nilai indeks pada triwulan sebelumnya.

Perhitungan ini hanya bisa dilakukan bila periode pembanding tersedia dan kedua nilai indeks punya basis serta definisi yang sebanding. Analisis IHPR dalam proyek ini menggambarkan perkembangan harga properti residensial, bukan memperkirakan harga jual satu rumah.

### 2.1.3 Housing Backlog

*Housing backlog* adalah indikator yang menyangkut kesenjangan antara kebutuhan hunian masyarakat dan kondisi pemenuhan kepemilikan atau ketersediaan hunian, memakai definisi yang berlaku di sumber data. Indikator ini menunjukkan tantangan pemenuhan kebutuhan perumahan di suatu wilayah.

Pemanfaatan data backlog menuntut perhatian pada definisi operasional, cakupan populasi, satuan, dan metode perhitungan sumber. Definisi yang berbeda menghasilkan angka yang tidak sebanding. Dua jenis backlog dengan dasar penghitungan berbeda tidak bisa dijumlahkan atau diperlakukan sebagai satu ukuran tanpa penjelasan metodologis.

Sebagian baris backlog tidak punya nilai pada periode atau wilayah tertentu. Kondisi itu perlu dibedakan dari nilai nol. Nilai yang tidak tersedia berarti informasi tidak tercatat atau tidak bisa diperoleh, sedangkan nol berarti pengukuran menghasilkan angka nol. Pembedaan ini menjaga ketepatan interpretasi.

Housing Market Intelligence memakai data backlog sebagai salah satu indikator kebutuhan hunian dan menyajikannya sesuai definisi serta keterbatasan sumber, tanpa klaim yang melampaui cakupan pengukurannya.

### 2.1.4 Kondisi Perumahan

Kondisi perumahan menggambarkan karakteristik dan kualitas hunian masyarakat. Cakupannya bisa(status kepemilikan, kondisi fisik bangunan, fasilitas dasar, dan karakteristik tempat tinggal lain) sesuai ketersediaan data.

Data kondisi perumahan memberi konteks tambahan. Indeks harga menunjukkan perubahan harga properti, indikator kondisi perumahan menunjukkan keadaan hunian yang ditempati masyarakat. Keduanya punya fungsi analitik yang berbeda dan bisa dipakai berdampingan.

Proyek ini memakai data kondisi perumahan sebagai informasi pendukung, dengan pengolahan dan penyajian yang tetap mengikuti definisi variabel serta cakupan data yang diterbitkan sumber.

### 2.1.5 Informasi Proyek Perumahan

Informasi proyek perumahan berkaitan dengan proyek pembangunan atau pengembangan perumahan. Atributnya bisa memuat identitas proyek, lokasi, pengembang, jumlah unit, dan status proyek sesuai yang tersedia di sumber.

Data proyek memperlihatkan persebaran dan karakteristik proyek perumahan yang tercatat. Status proyek yang tercatat tidak otomatis berarti jumlah rumah tersedia untuk dibeli atau unit yang belum terjual. Interpretasi data mengikuti arti setiap atribut dan mekanisme pencatatan penyedia data.

Dalam proyek ini, informasi proyek dipakai sebagai konteks pendukung untuk memahami persebaran dan perkembangan proyek. Data ini bukan pengukuran langsung atas total stok rumah yang tersedia di pasar.

### 2.1.6 Data Sosial Ekonomi sebagai Konteks Analisis

Kondisi sosial ekonomi masyarakat berkaitan dengan kebutuhan dan karakteristik pasar perumahan. Jumlah penduduk, tingkat kesejahteraan, kondisi ekonomi, dan karakteristik rumah tangga memberi konteks kebutuhan hunian di suatu wilayah.

Data sosial ekonomi tidak menunjukkan harga properti atau tingkat ketersediaan rumah secara langsung. Nilainya ada sebagai variabel kontekstual untuk membantu menjelaskan perbedaan karakteristik antarwilayah. Penggabungannya dengan indikator perumahan menuntut kesesuaian periode, cakupan wilayah, dan definisi variabel.

Proyek ini memakai data sosial ekonomi sebagai informasi pendukung, supaya analisis tidak berhenti di indikator harga dan tetap mempertimbangkan karakteristik wilayah dan masyarakat.

## 2.2 Integrasi Data dan Data Engineering {#2-2-integrasi-data-dan-data-engineering}

### 2.2.1 Integrasi Data Multi-Sumber

Integrasi data menggabungkan informasi dari beberapa sumber ke dalam satu struktur yang bisa dipakai bersama untuk kebutuhan analisis. Proses ini dibutuhkan ketika data yang diperlukan tersebar di berbagai sistem atau lembaga dengan format, struktur, dan karakteristik berbeda.

Integrasi multi-sumber menuntut kesesuaian struktur data, keseragaman format, konsistensi definisi variabel, kesesuaian periode pengamatan, dan kesesuaian identitas wilayah. Perbedaan pada aspek itu bisa menggagalkan penggabungan atau menghasilkan hubungan data yang keliru.

Tantangan terberat ada pada wilayah. Kode dan penamaan wilayah administrasi berbeda antarlembaga, dan perubahan batas wilayah dari waktu ke waktu memengaruhi kesesuaian data antarperiode. Karena itu, integrasi butuh referensi wilayah yang konsisten dan mekanisme pemetaan yang bisa ditelusuri.

Dimensi waktu punya syarat serupa. Data dengan frekuensi tahunan, triwulanan, dan periode pembaruan berbeda tidak bisa langsung dibandingkan tanpa penyesuaian. Setiap data harus mempertahankan informasi periode pengamatan dan waktu pembaruan supaya pengguna paham konteks temporalnya.

Housing Market Intelligence menerapkan integrasi multi-sumber untuk menghubungkan informasi harga, kebutuhan hunian, kondisi perumahan, sosial ekonomi, dan proyek perumahan, sambil mempertahankan karakteristik serta definisi asli setiap sumber.

### 2.2.2 Data Engineering

*Data Engineering* bidang yang berfokus pada perancangan, pembangunan, dan pemeliharaan sistem untuk mengumpulkan, menyimpan, memproses, serta menyediakan data agar bisa dipakai dalam analisis. Aktivitasnya mencakup akuisisi data, transformasi, validasi kualitas, pengelolaan penyimpanan, dan pengaturan alur pemrosesan.

Kualitas hasil analisis mengikuti kualitas data yang dipakai. Data dari berbagai sumber perlu diproses sistematis supaya punya struktur yang konsisten dan bisa dipakai ulang. Karena itu Data Engineering tidak berhenti pada pemindahan data, tetapi juga memastikan data hasilnya memenuhi kebutuhan analisis.

Dalam proyek ini, Data Engineering membangun alur pengolahan dari sumber sampai tabel analitik. Setiap dirancang agar bisa dijalankan ulang, diperiksa hasilnya, serta ditelusuri perubahan dan sumber informasinya.

### 2.2.3 Data Pipeline

*Data pipeline* adalah rangkaian proses yang mengatur perpindahan dan pengolahan data dari sumber menuju sistem penyimpanan atau tujuan akhir. Tahapannya bisa berupa pengambilan data, pemeriksaan struktur, pembersihan, transformasi, validasi, dan penyimpanan.

Pipeline yang baik memperhatikan konsistensi proses, kemampuan dijalankan ulang, penanganan kesalahan, pencatatan aktivitas, serta kemudahan pemeliharaan. Dokumentasi proses dan pencatatan hasil eksekusi dibutuhkan supaya kegagalan pada tahapan tertentu bisa diidentifikasi dan diperbaiki.

Proyek ini memakai pipeline untuk mengelola pemrosesan data dari sumber mentah sampai pembentukan tabel Gold, dilengkapi pemeriksaan hasil dan pencatatan eksekusi agar konsistensi keluaran bisa dievaluasi.

### 2.2.4 ETL dan ELT

ETL (*Extract, Transform, Load*) adalah pendekatan integrasi data dengan tiga tahap utama. Tahap *Extract* mengambil data dari sumber, tahap *Transform* membersihkan dan mengubah data sesuai kebutuhan, tahap *Load* menyimpan hasil transformasi ke sistem tujuan.

ELT (*Extract, Load, Transform*) memuat data ke sistem penyimpanan lebih dulu, lalu mentransformasi di dalam sistem tersebut. Pendekatan ini menyisakan data mentah sehingga bisa diproses ulang bila aturan analisis berubah.

Keduanya punya karakteristik dan kebutuhan implementasi berbeda, dan pemilihan bergantung pada arsitektur penyimpanan, kemampuan komputasi, karakteristik sumber data, serta kebutuhan pemrosesan. Arsitektur Lakehouse memanfaatkan prinsip menyimpan data mentah lebih dulu, lalu mentransformasi secara bertahap di lapisan berikutnya.

### 2.2.5 Data Quality

*Data quality* adalah tingkat kesesuaian data terhadap kebutuhan penggunaan dan analisis. Kualitas data dinilai lewat beberapa dimensi:

1. **Accuracy**, yaitu tingkat ketepatan data dalam merepresentasikan informasi yang dimaksud.
2. **Completeness**, yaitu tingkat kelengkapan atribut atau catatan yang dibutuhkan.
3. **Consistency**, yaitu kesesuaian nilai dan struktur data antarbagian atau antarsumber.
4. **Validity**, yaitu kesesuaian data terhadap aturan, format, dan batasan yang ditetapkan.
5. **Timeliness**, yaitu kesesuaian waktu ketersediaan data dengan kebutuhan penggunaannya.
6. **Uniqueness**, yaitu tidak adanya pencatatan ganda yang tidak semestinya.

Pemeriksaan kualitas data dipakai untuk menemukan kesalahan, ketidaksesuaian, dan keterbatasan sebelum data masuk analisis. Permasalahan yang sering muncul berupa duplikasi catatan, nilai kosong, kesalahan tipe data, ketidaksesuaian kode wilayah, serta nilai yang melanggar aturan validasi.

Penanganannya harus mempertimbangkan konteks sumber. Nilai yang tidak tersedia tidak selalu bisa diganti angka nol atau estimasi. Data yang terlihat tidak lazim pun tidak selalu salah, sebab bisa merepresentasikan kondisi yang memang terjadi. Validasi karena itu perlu aturan yang jelas dan dokumentasi keputusan pengolahan.

### 2.2.6 Data Cleaning dan Standardisasi

*Data cleaning* proses mengidentifikasi dan menangani permasalahan pada data, seperti duplikasi, kesalahan format, nilai tidak valid, dan ketidaksesuaian struktur, dengan tujuan menghasilkan data yang bisa dipakai konsisten dalam analisis.

Standardisasi menyeragamkan format, struktur, dan representasi nilai agar data dari berbagai sumber bisa diintegrasikan. Pada data pasar perumahan, standardisasi mencakup penyesuaian format periode, penyeragaman tipe data, pemetaan kode wilayah, dan penyamaan struktur atribut yang punya makna sejenis.

Pembersihan dan standardisasi harus mempertahankan informasi asal data. Setiap perubahan harus bisa ditelusuri supaya pengguna paham bagaimana data mentah berubah menjadi data siap analisis.

## 2.3 Data Lakehouse Architecture {#2-3-data-lakehouse-architecture}

### 2.3.1 Data Lake

*Data lake* adalah sistem penyimpanan terpusat yang menampung data dalam berbagai format, terstruktur, semi-terstruktur, maupun tidak terstruktur. Data disimpan dalam bentuk aslinya sebelum ditransformasi untuk kebutuhan tertentu.

Keunggulan data lake terletak pada fleksibilitas penyimpanan dan kemampuannya menampung data dari berbagai sumber. Data mentah yang tersimpan juga bisa dipakai ulang bila kebutuhan analisis berubah. Penyimpanan tanpa pengelolaan dan dokumentasi yang memadai, di sisi lain, menyulitkan pencarian, pemahaman, dan pengendalian kualitas data.

### 2.3.2 Data Warehouse

*Data warehouse* adalah sistem penyimpanan yang dirancang untuk mendukung analisis dan pelaporan. Isinya umumnya sudah melewati transformasi dan disusun dengan struktur yang mendukung query, agregasi, serta pelaporan.

Data warehouse mempermudah penyajian informasi karena data sudah disiapkan sesuai kebutuhan analitik. Pemuatan dan pengelolaannya, di sisi lain, menuntut struktur dan aturan transformasi yang lebih terdefinisi.

### 2.3.3 Data Lakehouse

*Data Lakehouse* adalah pendekatan arsitektur data yang memadukan fleksibilitas penyimpanan data lake dengan kemampuan pengelolaan dan analisis yang umumnya ada pada data warehouse. Arsitektur ini mengelola data mentah dan data hasil transformasi dalam satu lingkungan penyimpanan yang mendukung pemrosesan analitik.

Pendekatan Lakehouse mendukung pengelolaan data dalam berbagai tahap, mulai dari penyimpanan data sumber sampai penyediaan data siap analisis. Format penyimpanan terbuka dan lapisan pengelolaan transaksional membantu menjaga konsistensi data serta mendukung proses pembaruan.

Housing Market Intelligence memakai arsitektur Lakehouse sebagai fondasi pengelolaan data dari berbagai sumber. Pengolahan berjalan bertahap agar akuisisi, validasi, standardisasi, dan penyajian data analitik bisa dilakukan terstruktur.

### 2.3.4 Medallion Architecture

*Medallion Architecture* adalah pola pengorganisasian data dalam arsitektur Lakehouse yang membagi data ke beberapa lapisan menurut tingkat pengolahannya. Tiga lapisan yang umum dipakai adalah Bronze, Silver, dan Gold.

**1. Bronze Layer**

Bronze adalah lapisan awal yang menyimpan data hasil akuisisi dari sumber. Data di sini dipertahankan sedekat mungkin dengan bentuk aslinya agar bisa dipakai sebagai arsip dan dasar pemrosesan lanjutan.

Penyimpanan di Bronze memungkinkan transformasi diulang bila aturan pengolahan berubah. Informasi mengenai sumber dan proses akuisisi juga bisa dipertahankan sebagai bagian dari dokumentasi asal data.

**2. Silver Layer**

Silver menyimpan data setelah melewati pembersihan, validasi, dan standardisasi. Pada tahap ini struktur dan tipe data diperiksa, nilai tidak valid diidentifikasi, serta atribut wilayah dan periode diseragamkan sesuai kebutuhan integrasi.

Silver berfungsi sebagai lapisan data terstandar untuk berbagai proses analitik, dengan kualitas dan konsistensi yang lebih baik dibandingkan Bronze.

**3. Gold Layer**

Gold berisi data yang sudah disusun dan ditransformasikan untuk kebutuhan analisis atau penyajian. Isinya bisa berupa tabel fakta, tabel dimensi, agregasi, maupun keluaran analitik yang disesuaikan dengan kebutuhan pengguna.

Housing Market Intelligence memakai Gold untuk menyediakan data indeks harga, pertumbuhan indeks, kebutuhan hunian, kondisi perumahan, sosial ekonomi, informasi proyek, dan referensi wilayah. Keluaran itu menjadi sumber data bagi API dan dashboard.

### 2.3.5 Delta Lake dan Format Parquet

Delta Lake adalah lapisan penyimpanan di atas format file terbuka yang menyediakan pengelolaan tabel, termasuk transaksi, pencatatan perubahan, serta pengendalian skema. Transaction log mencatat perubahan pada tabel sehingga penulisan dan pembaruan data bisa dikelola lebih konsisten.

Salah satu kemampuan Delta Lake adalah dukungan transaksi ACID (*Atomicity, Consistency, Isolation, Durability*). Prinsip itu menjaga keandalan operasi data: perubahan dikelola sebagai transaksi dan tidak meninggalkan kondisi data yang tidak konsisten ketika proses gagal.

Delta Lake juga mendukung operasi MERGE atau *upsert*, yaitu mekanisme untuk memperbarui data yang sudah ada sekaligus menambahkan data baru berdasarkan kondisi pencocokan. Operasi ini berguna saat pembaruan data terjadi pada catatan yang sudah tersimpan.

Apache Parquet adalah format penyimpanan kolumnar yang mendukung pemrosesan dan analisis data secara efisien. Format kolumnar membuat sistem hanya membaca kolom yang dibutuhkan saat menjalankan query, sehingga jumlah data yang dibaca berkurang.

Proyek ini memakai Delta Lake untuk mengelola tabel pada proses pengolahan data, dan Parquet sebagai format penyimpanan data analitik yang bisa dibaca berbagai perangkat pengolahan data.

## 2.4 Teknologi Pengolahan dan Penyajian Data {#2-4-teknologi-pengolahan-dan-penyajian-data}

### 2.4.1 Apache Spark dan PySpark

Apache Spark adalah mesin pemrosesan data yang mendukung pengolahan berskala besar lewat komputasi terdistribusi. Kemampuannya mencakup transformasi data, agregasi, penggabungan tabel, dan analisis melalui API terintegrasi.

PySpark adalah antarmuka Python untuk Apache Spark, jadi pengembang menjalankan proses pemrosesan data dengan bahasa Python. API berbasis DataFrame di dalamnya mendukung pemilihan kolom, penyaringan, penggabungan tabel, pengelompokan, dan agregasi.

Housing Market Intelligence memakai PySpark untuk mengolah data dari berbagai sumber, mentransformasi, dan membentuk tabel Silver serta Gold. Bentuk tahapan yang bisa dijalankan dan diuji ulang membuat transformasi mudah diperiksa.

### 2.4.2 Batch Processing

*Batch processing* adalah metode pemrosesan data dengan mengolah sekumpulan data dalam satu rangkaian eksekusi. Metode ini pas untuk pengolahan data historis, transformasi berkala, agregasi, dan proses ETL yang tidak menuntut hasil seketika.

Data yang diproses sudah tersedia lebih dulu. Sistem lalu menjalankan serangkaian operasi sampai menghasilkan keluaran yang diharapkan. Validasi, pencatatan hasil, dan pemeriksaan konsistensi bisa dijalankan pada setiap eksekusi.

Proyek ini memakai batch processing untuk membangun dan memperbarui tabel analitik dari data yang tersedia. Pilihan itu sesuai dengan kebutuhan utama proyek, yaitu menghasilkan data terstruktur yang bisa diperbarui dan dipakai untuk analisis, bukan pemrosesan aliran data secara real-time.

### 2.4.3 Orchestration dan Logging

*Orchestration* adalah pengaturan dan pengendalian urutan pelaksanaan tahapan dalam pipeline. Orchestration memastikan tiap proses berjalan sesuai ketergantungan yang ditentukan, sehingga tahapan yang butuh hasil proses sebelumnya tidak jalan sebelum datanya tersedia.

Logging adalah mekanisme pencatatan aktivitas dan hasil eksekusi sistem. Yang dicatat bisa berupa waktu pelaksanaan, tahapan yang dijalankan, durasi proses, status keberhasilan, serta informasi kesalahan. Logging membantu pemantauan, penelusuran masalah, dan evaluasi konsistensi pipeline.

Pengaturan eksekusi dan pencatatan aktivitas dipakai di proyek ini untuk memastikan proses pengolahan bisa dijalankan ulang dan diperiksa hasilnya. Pendekatan itu juga memudahkan identifikasi ketika salah satu tahapan gagal.

### 2.4.4 Analisis Data Deskriptif dan Deret Waktu

Analisis data deskriptif menggambarkan karakteristik suatu kumpulan data lewat ukuran ringkasan, distribusi, perbandingan, dan visualisasi. Pendekatan ini dipakai untuk memahami pola data, menemukan perbedaan antar kelompok, dan melihat perubahan pada dimensi tertentu.

Pada analisis pasar perumahan, pendekatan deskriptif bisa membandingkan indeks harga antarwilayah, mengamati perbedaan menurut tipe rumah, dan melihat perkembangan indikator dari satu periode ke periode berikutnya.

Analisis deret waktu (*time series analysis*) bekerja pada data yang dicatat menurut urutan waktu, sehingga perubahan nilai dari waktu ke waktu bisa diamati. Untuk IHPR, pendekatan ini dipakai melihat perkembangan indeks dan menghitung tingkat pertumbuhannya.

Analisis deret waktu deskriptif perlu dibedakan dari peramalan. Pengamatan tren dan perhitungan pertumbuhan historis tidak otomatis menghasilkan prediksi periode mendatang. Proyek ini karena itu membatasi analisis pada pengamatan historis dan perbandingan indikator yang tersedia.

### 2.4.5 Application Programming Interface (API)

*Application Programming Interface* (API) adalah mekanisme komunikasi yang memungkinkan satu aplikasi mengakses fungsi atau data sistem lain lewat antarmuka yang ditentukan. API memisahkan proses pengolahan data dari aplikasi yang menyajikan informasi kepada pengguna.

Dalam sistem analitik, API berperan sebagai penghubung antara penyimpanan data hasil pengolahan dan aplikasi yang membutuhkannya. Aplikasi meminta data dengan parameter tertentu, seperti periode, wilayah, atau kategori indikator.

Housing Market Intelligence memakai API untuk menyediakan akses ke tabel Gold agar hasilnya bisa dimanfaatkan aplikasi dashboard. Pemisahan itu membuat pengolahan data dan penyajian informasi bisa dikembangkan terpisah, tetapi tetap terhubung lewat antarmuka terdefinisi.

### 2.4.6 Dashboard dan Visualisasi Data

Dashboard adalah antarmuka visual untuk menyajikan informasi penting dari kumpulan data dalam bentuk yang mudah dipahami. Isinya bisa menggabungkan grafik garis, grafik batang, tabel, indikator ringkasan, dan fitur penyaringan.

Visualisasi membantu pengguna memahami pola, perbandingan, dan perubahan yang sulit diamati pada tabel mentah. Bentuk visualisasi harus disesuaikan dengan karakteristik data dan tujuan analisis. Grafik garis menggambarkan perubahan indeks dari waktu ke waktu, grafik batang membandingkan nilai antarwilayah atau kategori.

Dashboard analitik yang baik memperhatikan kejelasan label, satuan, periode, sumber data, dan definisi indikator. Keterbatasan data juga perlu ditampilkan supaya pengguna tidak menarik kesimpulan yang melampaui cakupan analisis.

Di proyek ini, dashboard Housing Market Intelligence dirancang sebagai sarana eksplorasi informasi pasar perumahan. Pengguna bisa melihat perkembangan indikator, membandingkan wilayah atau tipe rumah, dan mengakses informasi pendukung dari data yang tersedia di lapisan Gold.

## 2.5 Evaluasi Kualitas Data dan Sistem {#2-5-evaluasi-kualitas-data-dan-sistem}

### 2.5.1 Validasi Data

Validasi data adalah pemeriksaan untuk memastikan data memenuhi aturan dan persyaratan yang ditetapkan. Pemeriksaannya bisa menyangkut struktur tabel, tipe data, kelengkapan atribut, keunikan kunci, konsistensi relasi, dan kesesuaian nilai dengan aturan domain.

Di dalam pipeline, validasi dibutuhkan untuk menemukan kesalahan sebelum data diteruskan ke tahap berikutnya. Hasil validasi menentukan apakah data bisa diproses, perlu diperbaiki, atau harus ditandai sebagai data yang belum memenuhi persyaratan.

Proyek ini menerapkan validasi pada tahap pengolahan data untuk memeriksa kualitas tabel dan konsistensi hasil transformasi. Hasil penyimpanan juga diperiksa, supaya data yang terbentuk bisa dibaca kembali dan dipakai proses selanjutnya.

### 2.5.2 Reproducibility dan Idempotency

*Reproducibility* adalah kemampuan menghasilkan kembali proses atau hasil yang konsisten dari data masukan, konfigurasi, dan prosedur yang sama. Kemampuan itu penting dalam pengembangan sistem analitik karena memungkinkan proses pengolahan diperiksa dan diulang.

*Idempotency* adalah karakteristik operasi yang, dijalankan berulang dengan kondisi masukan sama, tidak menghasilkan perubahan keluaran yang tidak diharapkan. Sifat ini mencegah duplikasi atau perubahan data yang tidak terkendali ketika proses dijalankan lagi.

Kedua konsep itu dievaluasi dengan membandingkan keluaran beberapa eksekusi pada kondisi sama. Kalau hasilnya konsisten, pipeline punya dasar yang lebih kuat untuk dipakai berulang.

Housing Market Intelligence memakai reproducibility dan idempotency sebagai dasar evaluasi keandalan proses pengolahan data, khususnya untuk memastikan pembangunan tabel analitik bisa dijalankan ulang dengan hasil yang sama.

## 2.6 Keamanan dan Tata Kelola Data {#2-6-keamanan-dan-tata-kelola-data}

Pengelolaan data di lingkungan cloud menuntut kejelasan tiga hal: siapa yang boleh melakukan apa, dari mana data berasal, dan bagaimana setiap perubahan tercatat. Ketiganya adalah inti tata kelola data, dan ketiganya diterapkan pada proyek ini.

Yang pertama adalah keterlacakan asal data (*lineage*), yaitu kemampuan menelusuri kembali satu angka di tabel Gold sampai ke berkas sumber aslinya. Pada proyek ini, setiap tabel Gold membawa metadata asal, periode sumber, dan jejak transformasi, sehingga angka di dashboard bisa ditelusuri sampai ke publikasi lembaga yang menghasilkannya. Setiap tabel juga membawa kolom `decision_status` yang menandai apakah substansi tabelnya sudah final atau masih menunggu keputusan manusia.

Yang kedua adalah pembatasan akses berbasis peran (*role-based access control*, RBAC). Setiap pengguna dan setiap layanan hanya memperoleh hak sesuai tanggung jawabnya. Pada deployment Azure, akses ke storage diberikan lewat peran per container, bukan lewat kunci yang dibagikan ke semua orang. Otorisasi antar komponen memakai *managed identity*, sehingga tidak ada password atau access key yang tersimpan di dalam kode maupun berkas konfigurasi. Rahasia disimpan di Key Vault, dan pembacaan dari mesin lokal ditolak karena aturan RBAC, bukan karena kesalahan konfigurasi.

Yang ketiga adalah tata kelola atas data yang bermasalah. Data bermasalah tidak dihapus diam-diam, melainkan ditandai atau dipisahkan ke tabel karantina, seperti `gold_geography_exceptions` yang memuat kasus wilayah yang tidak bisa dipetakan secara otomatis. Setiap proses juga menyimpan bukti eksekusi berupa log, sidik jari isi berkas, dan laporan validasi, sehingga hasil pipeline bisa ditelusuri ulang setelah kejadian.

## 2.7 CI/CD dan Otomatisasi Pipeline {#2-7-cicd-dan-otomatisasi-pipeline}

Perubahan kode dan perubahan data sama-sama perlu melewati pengujian otomatis sebelum dipakai. Pada proyek ini, setiap push ke repositori utama menjalankan rangkaian pemeriksaan berurutan: pemasangan dependensi, uji unit dan integrasi, validasi kontrak data Gold, lalu pemeriksaan tipe dan build produksi frontend untuk dua varian antarmuka. Push yang gagal berhenti di gerbang CI dan tidak pernah sampai ke branch utama. Dengan begitu, branch utama selalu berisi keadaan yang lolos seluruh pemeriksaan.

 Orkestrasi di sisi cloud memakai Azure Data Factory. Pipeline `PL_EndToEnd` menjalankan rangkaian Bronze, gate checksum, Silver, dan Gold, sementara `PL_GoldOnly` menjadi pipeline bantu yang menjalankan tahap Gold dengan memanfaatkan Silver yang sudah ada di ADLS, sehingga perbaikan pada Gold tidak perlu membayar pengunduhan dan pemrosesan Bronze-Silver lagi. Jadwal harian `TR_Daily_Refresh` memanggil pipeline tersebut, namun sengaja dibiarkan dalam keadaan tidak aktif. Notebook Spark di Synapse dibangun dari skrip Python yang sama dengan pipeline lokal, sehingga perbaikan bug ditulis di satu tempat dan tidak pernah ada versi yang berbeda antara lingkungan lokal dan cloud. Perlu ditegaskan batasnya: CI yang berjalan di repositori ini **memeriksa**, belum **menerbitkan** ke Azure. Publish bundle repo, unggah tabel Gold ke ADLS, dan deploy Function App dikerjakan manual lewat skrip terpisah. Konsekuensinya repositori dan cloud bisa berbeda tanpa ada yang memberi peringatan otomatis, dan hal itu pernah terjadi - pipeline `PL_GoldOnly` yang justru satu-satunya pipeline `Succeeded` awalnya hanya ada di Azure, dan dua notebook Bronze tertinggal satu versi di Synapse. Keduanya sudah dicocokkan ulang pada 7 Desember 2026, dan dari sekarang pipeline serta notebook yang dipakai di Azure bisa dibangun ulang langsung dari isi repositori.

Model prediksi mengikuti pola yang sama dengan satu perbedaan penting: kandidat model tidak pernah dipromosikan secara otomatis. Alur retraining menghasilkan artefak kandidat, memastikan champion yang terpasang tidak berubah secara diam-diam, membuka issue untuk tinjauan manusia, lalu membuka pull request. Promosi hanya terjadi melalui pull request yang disetujui manusia, sehingga angka yang sedang ditampilkan ke pengguna tidak pernah berganti tanpa keputusan yang disengaja.

## 2.8 Optimasi Biaya dan Sumber Daya Cloud {#2-8-optimasi-biaya-dan-sumber-daya-cloud}

Pemakaian cloud menimbulkan biaya yang tumbuh seiring volume data, frekuensi pemrosesan, dan jumlah layanan yang hidup. Biaya karena itu diperlakukan sebagai bagian dari perancangan, bukan sebagai hal yang baru terlihat setelah proyek selesai.

Sumber daya yang tidak terpakai membuat biaya tetap berjalan di latar belakang. Spark pool `sparkpc` dikonfigurasi dengan jeda otomatis lima menit sehingga padam ketika tidak ada proses, dan jadwal pemrosesan harian sengaja dibiarkan tidak aktif karena biaya runtime komputasi harian lebih besar daripada pemrosesan manual yang jarang dilakukan. Azure Functions pada paket Consumption dipakai untuk menyajikan API dan dashboard, sehingga biaya mengikuti jumlah permintaan, bukan jumlah server yang menyala terus-menerus. Alert anggaran pada subscription disetel pada ambang 80 persen dari pagu bulanan, dengan auto-shutdown dimatikan agar keputusan diambil manusia, bukan oleh sistem secara sepihak.

Pemilihan format penyimpanan ikut memengaruhi biaya. Lapisan Gold disimpan sebagai Parquet dengan kompresi Snappy, sehingga sepuluh tabel dengan 49.394 baris hanya membutuhkan sekitar 4,9 MB dan bisa dibaca tanpa menyalakan mesin komputasi besar. Parameter dan kapasitas komputasi disesuaikan dengan ukuran data serta frekuensi pemrosesan, sehingga biaya sebanding dengan nilai yang dihasilkan.

Pagu biaya satu langganan menjadi penentu tambahan. Tidak ada resource Azure baru yang dibuat tanpa perhitungan dampaknya lebih dulu, dan pemangkasan biaya komputasi menjadi salah satu kriteria kelulusan proyek, bukan sekadar catatan pelengkap.

## 2.9 Sintesis Tinjauan Pustaka dan Keterkaitannya dengan Research Question {#2-9-sintesis-tinjauan-pustaka-dan-keterkaitannya-dengan-research-question}

Tinjauan pustaka pada bagian-bagian sebelumnya saling menyambung. Indikator pasar perumahan punya definisi, satuan, dan cakupan yang berbeda satu sama lain, sehingga integrasi data menuntut penyesuaian struktur, periode, dan wilayah sebelum tabelnya bisa dibaca berdampingan.

Dari sisi pengelolaan data, pendekatan Data Engineering dan arsitektur Lakehouse memberi landasan untuk mengolah data secara bertahap. Medallion Architecture menata data mulai dari bentuk mentah pada Bronze, data yang sudah dibersihkan dan distandardisasi pada Silver, sampai data siap analisis pada Gold. PySpark, Delta Lake, dan Parquet mendukung transformasi serta pengelolaan tabel di sepanjang jalur itu.

Data pada lapisan Gold kemudian dipakai untuk analisis deskriptif dan penyajian lewat API serta dashboard. Analisisnya terfokus pada pengamatan perkembangan indeks, perbandingan antarwilayah dan tipe rumah, serta penyajian indikator pendukung. Validasi, reproducibility, dan idempotency dipakai untuk memastikan proses pengolahan berjalan konsisten.

Sisi operasional juga menjadi bagian dari sintesis, bukan lampiran teknis. Tata kelola data dan keamanan menentukan siapa yang boleh mengakses data dan bagaimana asal-usulnya ditelusuri, CI/CD memastikan perubahan kode maupun data tidak pernah lolos tanpa pengujian, dan optimasi biaya menentukan apakah arsitektur yang sama masih layak dijalankan dalam batas anggaran langganan. Ketiganya selalu menjadi bagian dari keputusan proyek, bukan sekadar pelengkap teknis.

Keterkaitan tinjauan pustaka dengan pertanyaan penelitian dirangkum berikut ini.

| Research Question | Landasan teori yang mendukung | Penerapan dalam proyek |
|---|---|---|
| RQ1 - Data Engineering dan pengelolaan data | Integrasi data multi-sumber, Data Engineering, Data Pipeline, ETL/ELT, Data Quality, Data Lakehouse, Medallion Architecture, Delta Lake, dan Parquet | Pembangunan pipeline Bronze, Silver, dan Gold beserta validasi kualitas dan konsistensi data |
| RQ2 - Analisis indikator pasar perumahan | Pasar perumahan, IHPR, pertumbuhan indeks, *housing backlog*, kondisi perumahan, informasi proyek, data sosial ekonomi, dan analisis deskriptif | Analisis tren indeks, perbandingan wilayah dan tipe rumah, serta penyajian indikator pendukung |
| RQ3 - Integrasi dan penyajian informasi analitik | API, dashboard, visualisasi data, dan evaluasi sistem | Penyediaan data Gold melalui API dan penyajian informasi dalam dashboard interaktif |

### 2.9.1 Relevansi dan Kekinian Sumber {#2-9-1-relevansi-dan-kekinian-sumber}

Tinjauan pustaka ini bertumpu pada dua lapis sumber. Lapis pertama adalah dokumen resmi lembaga yang jadi sumber data proyek ini, yaitu publikasi Survei Harga Properti Residensial dan IHPR Primer dari Bank Indonesia, publikasi StatPer 2026 beserta tabel statistik kondisi perumahan dari BPS, dan dataset SUP-001 sampai SUP-007 dari BP Tapera. Vintase data yang dipakai pada pipeline adalah SHPR 2025Q3 dan 2026Q3, StatPer 2026, IHPP 2025, serta data supply Tapera per Juli 2026.

Lapis kedua adalah literatur konsep yang dipakai untuk membingkai pendekatan teknis, mencakup definisi dan praktik data engineering, pipeline, ETL/ELT, kualitas data, arsitektur lakehouse, medallion architecture, Delta Lake, format Parquet, pemrosesan batch, API, dashboard, keamanan data, CI/CD, dan optimasi biaya cloud. Bagian 2.1 sampai 2.8 memakai literatur ini sebagai landasan, bukan sebagai temuan empiris baru.

Pilihan sumber itu mengikuti dua syarat. Pertama, sumber harus berasal dari lembaga resmi supaya definisi dan cakupan datanya bisa ditelusuri. Kedua, literatur konsep harus menjelaskan alasan pemilihan tiap konsep, sehingga landasan teori pada bab ini bisa ditelusuri ke sumber yang sama dengan implementasi pada Bab III.

## 2.10 Kedalaman Sintesis {#2-10-kedalaman-sintesis}

Tinjauan pustaka pada bab ini menyusun satu argumen, bukan daftar ringkasan sumber. Argumen itu bergerak dari definisi indikator, ke cara mengolah dan menggabungkannya, lalu ke cara menguji hasilnya.

Tahap pertama, tiap indikator pasar punya definisi, satuan, dan cakupan yang berbeda. Integrasi data karena itu menuntut penyesuaian struktur, periode, dan wilayah lebih dulu. Tahap kedua, arsitektur lakehouse menyediakan tempat penyesuaian itu. Lapisan Bronze, Silver, dan Gold memisahkan data mentah dari data yang sudah terolah. Setiap transformasi punya jejak di lapisan itu. Tahap ketiga, data Gold diuji lewat validasi, reproducibility, dan idempotency. Pengujian itu menjawab dua pertanyaan. Apakah keluaran pipeline memenuhi aturan yang ditetapkan. Apakah pipeline itu bisa dijalankan ulang dengan hasil sama.

Urutan argumentasi itu menentukan urutan implementasi pada proyek. Akuisisi dan pembersihan mendahului standardisasi wilayah dan periode. Standardisasi mendahului pembentukan tabel Gold. Tabel Gold mendahului penyajian lewat API dan dashboard.

## 2.11 Keterkaitan dengan Gap dan Research Question {#2-11-keterkaitan-dengan-gap-dan-research-question}

Tiga kesenjangan pada Bab I punya landasan teori yang sama-sama dibahas di bab ini. Keterkaitan itu dirangkum berikut.

| Kesenjangan pada Bab I | Landasan teori pada Bab II | Research Question yang menjawab |
|---|---|---|
| Integrasi informasi pasar perumahan dari sumber yang berbeda | 2.1.1 Pasar Perumahan, 2.1.2 IHPR, 2.1.3 Housing Backlog, 2.1.4 Kondisi Perumahan, 2.1.5 Informasi Proyek Perumahan, 2.1.6 Data Sosial Ekonomi, 2.2.1 Integrasi Data Multi-Sumber | RQ1 dan RQ2 |
| Pengelolaan dan standardisasi data yang konsisten dan bisa ditelusuri | 2.2.2 Data Engineering, 2.2.3 Data Pipeline, 2.2.4 ETL dan ELT, 2.2.5 Data Quality, 2.2.6 Data Cleaning dan Standardisasi, 2.3.1 sampai 2.3.5 Data Lakehouse Architecture, 2.4.1 sampai 2.4.3 teknologi pengolahan | RQ1 |
| Penyajian informasi analitik yang terintegrasi | 2.4.4 Analisis Deskriptif dan Deret Waktu, 2.4.5 API, 2.4.6 Dashboard, 2.5.1 Validasi Data, 2.5.2 Reproducibility dan Idempotency, 2.6 Keamanan dan Tata Kelola Data, 2.7 CI/CD dan Otomatisasi Pipeline, 2.8 Optimasi Biaya dan Sumber Daya Cloud | RQ2 dan RQ3 |

Tiap baris menunjukkan arah yang sama. Konsep di bab kedua dipakai untuk menjelaskan kenapa gap di bab pertama muncul. Konsep itu juga jadi dasar penerapan pada bab metodologi dan hasil.

# BAB III Metodologi {#bab-iii-metodologi}

1. ## Arsitektur Modul {#arsitektur-modul}

   Arsitektur platform dibangun dengan satu prinsip yang berlaku di semua modul: **data mengalir satu arah dan tidak pernah ditulis ulang di hulu**. Setiap modul punya satu tanggung jawab, dan keluarannya menjadi masukan tunggal modul berikutnya. Prinsip ini yang membuat pipeline bisa dijalankan ulang (idempoten), hasilnya bisa dibandingkan antar run, dan setiap angka di dashboard bisa ditelusuri sampai ke file sumber aslinya.

   Arsitektur ini bertumpu pada tiga lapis yang lazim dipakai untuk menyatukan data lake dan data warehouse, yaitu **Medallion Architecture** (Bronze → Silver → Gold), ditambah lapisan operasional **Audit** dan **Metadata** yang menyimpan bukti setiap proses. Lapis data (Bronze, Silver, Gold) bersifat immutable: setelah sebuah baris masuk ke Silver, ia tidak pernah diubah lagi; koreksi selalu dilakukan dengan menulis versi baru di lapis yang lebih rendah. Lapis Audit dan Metadata berbeda sifatnya, keduanya ditulis ulang setiap kali pipeline berjalan.

   Di atas lapis data berdiri dua lapis layanan: **lapis konsumsi** yang menyajikan data siap pakai ke pengguna (API Gold, API Prediksi, dashboard), dan **lapis orkestrasi** yang menjalankan pipeline dengan urutan ketergantungan yang tegas, baik di mesin lokal maupun di cloud Azure. Lapis orkestrasi cloud sudah punya trigger harian (`TR_Daily_Refresh`, 02:00 WIB) yang sengaja masih dimatikan karena boros biaya; sampai diaktifkan, pipeline di Azure dijalankan manual dari ADF portal.

   ### 3.1.1 Diagram Arsitektur End-to-End

   Diagram berikut menunjukkan keseluruhan alur, dari sumber data resmi sampai lapisan yang dilihat pengguna akhir.

   ```
   SUMBER RESMI (eksternal)
     Bank Indonesia (SHPR→IHPR, 5 file)   BPS (4 PDF + 10 tabel)   BP Tapera (14 file)
                 │                              │                        │
                 └──────────────────────────────┴────────────────────────┘
                                                │  unduh + checksum sha256
                                                ▼
   BRONZE — container `bronze`, 33 file, 167 MB, tidak pernah diubah
     data/raw/bank_indonesia/ (5) · data/raw/bps/ (14) · data/raw/bp_tapera/ (14)
     data/metadata/checksums.csv (33 entri)
     data/processed/  ← hasil parsing (CSV turunan) dari PDF, XLSX, dan ZIP
                                                │  8 langkah transformasi (PySpark + Delta Lake)
                                                ▼
   SILVER — container `silver`, 18 tabel Delta, 42 MB
     12 fact : fact_price_index, fact_price_growth, fact_housing_backlog,
               fact_housing_condition, fact_socioeconomic, fact_supply_event,
               fact_supply_project_latest, fact_supply_province_latest_state,
               fact_supply_regency_latest_state, fact_supply_developer_latest_state,
               fact_supply_province_monthly_events, fact_supply_type_monthly_events
      6 dim  : dim_province, dim_regency, dim_district, dim_geography,
               dim_period, dim_property_type
                                                │  build + backup otomatis
                                                ▼
   GOLD — container `gold`, 10 tabel Parquet, 4,9 MB, 49.394 baris
     dim_geo 3.235 · dim_wilayah_successor 32 · dim_period 117
     gold_price_index 2.680 · gold_price_growth 4.864
     gold_housing_backlog 2.212 · gold_housing_condition 1.148
     gold_socioeconomic 623 · gold_supply_project_latest 34.470
     gold_geography_exceptions 13
                                                │
                ┌───────────────────────────────┼───────────────────────────────┐
                ▼                               ▼                               ▼
   LAPIS KONSUMSI                       LAPIS AUDIT                    LAPIS ORKESTRASI
   • Gold API (14 rute)                 • gold_pipeline.log            • Lokal: run_gold_pipeline.py
   • Prediction API (4 endpoint,         • gold_pipeline_runs.csv       • Cloud: ADF trigger 02:00 WIB
     Anggota 3)                         • gold_validation.json           → Synapse Spark pool
   • Dashboard web (5 modul,             • gold_fingerprint.json        │
     Anggota 2)                         • gold_build_audit.json        │
   • ML Ridge h=1, h=2, h=4             • silver_digest.json          │
   ```

   ### 3.1.2 Ringkasan Modul dan Tanggung Jawabnya

   | # | Modul | Lokasi di repo | Tanggung jawab | Output |
   |---|---|---|---|---|
   | 1 | Akuisisi | `scripts/download_datasets.py`, `scripts/_bps_acquire.py` | Mengunduh 33 file sumber resmi dari BI, BPS, dan BP Tapera; mencatat token, cookie, dan URL kanonik ke `download_log.csv` | File mentah di `data/raw/`, log unduhan |
   | 2 | Bronze | `data/raw/`, `data/metadata/checksums.csv` | Menyimpan data apa adanya; menghasilkan manifest checksum sha256 sebagai bukti integritas | 33 file immutable + manifest |
   | 3 | Bronze (parsing) | `scripts/audit_shpr.py`, `scripts/parse_bps_statistics_tables.py`, `scripts/extract_sp2026_backlog.py` | Mengekstrak tabel dari PDF, XLSX, dan ZIP menjadi CSV turunan yang bisa dibaca mesin | `data/processed/` |
   | 4 | Silver | `scripts/run_silver_pipeline.py` + 8 skrip builder | Membersihkan, memvalidasi, dan menstandardkan data; menyamakan kode wilayah antar lembaga | 18 tabel Delta |
   | 5 | Gold | `scripts/_gold_build.py`, `scripts/build_gold.py`, `scripts/run_gold_pipeline.py` | Menyusun tabel siap analisis dengan grain dan kontrak yang sudah pasti; mencadangkan artefak lama sebelum menimpa | 10 tabel Parquet |
   | 6 | Validasi | `scripts/validate_gold.py` | Menjalankan 132 uji kontrak (T-*) terhadap tabel Gold: jumlah baris, key, join, dan nilai anomali | `gold_validation.json` |
   | 7 | Jejak audit | `scripts/silver_fingerprint.py`, `data/audit/gold/` | Merekam sha256 tiap tabel, mendeteksi perubahan, dan menyatakan apakah run ini identik dengan run sebelumnya | Log, fingerprint, build audit |
   | 8 | Konsumsi data | `scripts/gold_api.py` | Menyajikan data Gold lewat 14 rute REST read-only | JSON |
   | 9 | Prediksi | `ml/`, `prediction_api/` (Anggota 3) | Membangun model prediksi IHPR multi-horizon dan menyajikan hasil prediksi | `models/ihpr/*.joblib`, JSON prediksi |
   | 10 | Penyajian | `frontend/` (Anggota 2) | Dashboard web interaktif 5 modul yang membaca API Gold dan API Prediksi | Aplikasi web |
   | 11 | Orkestrasi | `scripts/run_gold_pipeline.py` (lokal), `adf/` + `synapse/` (cloud) | Menjalankan pipeline dengan urutan ketergantungan yang tegas; jadwal harian di cloud masih dimatikan demi biaya | Status run, log |

   ### 3.1.3 Modul Akuisisi dan Bronze

   Modul akuisisi bekerja pada tiga sumber resmi, masing-masing dengan karakter teknis yang berbeda sehingga butuh penanganan berbeda pula.

   **Bank Indonesia — SHPR/IHPR.** Bukan API, melainkan arsip ZIP berisi satu workbook Excel dengan tiga sheet: indeks nasional per tipe bangunan, indeks per kota per tipe, dan pertumbuhan QoQ serta YoY. URL-nya berpola per triwulan, jadi bisa dipetakan ke trigger terjadwal. Ada satu jebakan teknis yang sudah tertangani: `bi.go.id` memutus koneksi bila request memakai HTTP/2 tanpa *user agent* browser, sehingga request harus dipaksa memakai HTTP/1.1 dan *user agent* tersebut.

   **BPS — publikasi PDF dan tabel statistik.** Publikasi diambil lewat `webapi.bps.go.id` dengan token unduhan yang bersifat *session-scoped* dan wajib disertai cookie; token itu tidak pernah disimpan ke repo, melainkan diperoleh ulang di setiap unduhan. Tabel statistik BPS diambil dari payload JSON yang disematkan di halaman HTML, bukan dari endpoint JSON terpisah. Karena slug halaman tidak konsisten, bentuk kanonik `https://www.bps.go.id/id/statistics-table/2/<id>/index.html` dipakai sebagai basis — bentuk tanpa slug (`/2/<id>/`) justru mengembalikan 404. Ada satu batasan yang belum terpecahkan: Web API BPS secara resmi memerlukan *API key* yang belum dimiliki, sehingga jalur resmi itu belum dipakai dan seluruh BPS diambil lewat jalur unduhan publik.

   **BP Tapera — supply proyek perumahan.** Bebas API, 14 file CSV dan XLSX. Sifat datanya berbeda dari dua sumber lain: BI dan BPS bersifat *immutable* terhadap *vintage* tertentu, sedangkan Tapera bersifat *mutable* karena merekam kondisi supply terkini yang berubah setiap rilis. Konsekuensinya, manifest checksum diperbarui otomatis setiap unduhan Tapera sukses, sementara checksum BI dan BPS tetap dijaga.

   Bronze sendiri tidak melakukan apa pun selain menyimpan dan memverifikasi. Aturan yang dipegang: **file raw tidak pernah diubah, tidak pernah dihapus, dan tidak pernah ditulis ulang oleh tahap mana pun.** Yang tersedia hanyalah manifest `checksums.csv` berisi 33 entri (nama file, ukuran, sha256, waktu unduhan), dan fungsi `verify_raw_checksums()` yang dipakai sebagai gerbang sebelum Silver boleh jalan.

   ### 3.1.4 Modul Silver

   Silver adalah tempat seluruh rekonsiliasi antar lembaga terjadi. Pipeline Silver dijalankan lewat satu entry point, `scripts/run_silver_pipeline.py`, yang menjalankan delapan langkah berurutan:

   | # | Langkah | Isi |
   |---|---|---|
   | 1 | `build_geography_master` | Master geografi: kode resmi BPS + nama kecamatan |
   | 2 | `audit_shpr` | Ekstraksi workbook BI SHPR menjadi CSV turunan |
   | 3 | `map_tapera_geography` | Pemetaan nama wilayah Tapera → kode wilayah |
   | 4 | `analyze_tapera_semantics` | Penetapan semantik + tabel fact supply Tapera |
   | 5 | `build_silver_bi` | Tabel Silver Bank Indonesia |
   | 6 | `build_silver_bps` | Tabel Silver BPS |
   | 7 | `build_silver_tapera` | Agregasi Silver Tapera |
   | 8 | `validate_silver` | Validasi Silver |

   Hasilnya 18 tabel Delta: 12 tabel *fact* dan 6 tabel *dimension*. Penyimpanan memakai Delta Lake karena format ini menyimpan riwayat perubahan (tabel `_delta_log`) sehingga spark bisa melakukan *upsert* dan *time travel*, dan karena Delta membaca Parquet sebagai format fisiknya sehingga tabel Silver tetap bisa dibaca langsung dengan pandas tanpa Spark.

   Dua keputusan arsitektur Silver yang penting untuk dipahami:

   **Pertama, Silver adalah sumber baca-saja bagi Gold.** Silver tidak pernah ditulis ulang oleh proses Gold. Semua perbaikan atau penyesuaian hemat dilakukan di lapisan Gold, dan setiap penyesuaian itu dicatat di kolom provenance seperti `regency_code_source` sehingga bisa diaudit apakah nilai tersebut berasal dari Silver atau dari koreksi yang sah. Pada build terbaru, seluruh 34.470 baris `gold_supply_project_latest` ditandai `silver_fact`, karena registry pemetaan wilayah tervalidasi sudah masuk ke Silver dan seluruh kode wilayah tervalidasi berasal dari sana.

   **Kedua, Silver hanya berisi data yang sudah disepakati definisinya.**Ambil contoh, `gold_supply_project_latest` bukan "stok rumah tersedia". Kolom `metric_basis` diisi literal `latest_recorded_state_not_stock` untuk menegaskan bahwa isinya adalah status terakhir per proyek, bukan inventaris. keputusan ini diambil karena sumber Tapera memang hanya mencatat status proyek, sehingga membacanya sebagai stok akan menghasilkan kesimpulan yang salah.

   ### 3.1.5 Modul Gold

   Gold adalah lapis yang dirancang untuk langsung dikonsumsi. Setiap tabel Gold punya tiga hal yang terkunci: *grain* (satu baris berarti apa), daftar kolom, dan aturan validasi. Kontrak ini ditulis di `docs/gold_data_contracts.md`, `docs/gold_join_matrix.md`, dan `docs/gold_quality_rules.md`, lalu diuji ulang secara otomatis oleh validator.

   Untuk menjaga Silver tetap utuh, tabel Gold dibangun ke Parquet (bukan Delta) di direktori `data/gold/parquet/`.

   Sepuluh tabel Gold beserta jumlah baris hasil build 6 Desember 2026:

   | Tabel | Baris | Fungsi |
   |---|---|---|
   | `dim_geo` | 3.235 | Dimensi wilayah seragam seluruh Indonesia, satu baris per wilayah |
   | `dim_wilayah_successor` | 32 | Pemetaan nama/kode wilayah lama → baru (26 perubahan kode, 3 pemendekan label, 2 penggabungan nama tanpa kode terpisah, 1 perubahan metadata saja) |
   | `dim_period` | 117 | Dimensi waktu (kuartal, bulan) |
   | `gold_price_index` | 2.680 | Indeks harga properti residensial primer per wilayah, tipe bangunan, periode, dan *vintage* |
   | `gold_price_growth` | 4.864 | Pertumbuhan indeks QoQ dan YoY beserta atribut anomali |
   | `gold_housing_backlog` | 2.212 | Kebutuhan perumahan (backlog kepemilikan dan kelayakan) |
   | `gold_housing_condition` | 1.148 | Kondisi perumahan |
   | `gold_socioeconomic` | 623 | Konteks sosial ekonomi |
   | `gold_supply_project_latest` | 34.470 | Status terakhir tiap proyek perumahan tercatat |
   | `gold_geography_exceptions` | 13 | Karantina: baris wilayah yang belum bisa dipetakan ke kode resmi |

   Yang tidak boleh hilang dari tabel Gold adalah *traceability*. Setiap tabel membawa kolom `decision_status` yang mencatat keputusan kontrak yang mendasari substansinya. Empat keputusan governance (D1-f primary key `dim_geo`, D2 kontrak backlog, D3/D3-g tabel proyek dan kosakata `metric_basis`, D4 aturan anomali rebase 2002–2018) sudah ditandatangani manusia pada 7 Desember 2026, sehingga seluruh tabel berstatus *approved* dan isi tabel bisa dibekukan sebagai kontrak, bukan lagi diisi dengan tebakan.

   ### 3.1.6 Modul Validasi dan Jejak Audit

   Modul ini menjawab satu pertanyaan: "apakah data yang keluar dari pipeline ini boleh dipercaya, dan apakah hasilnya berubah sejak run lalu?".

   Validator Gold menjalankan **132 uji kontrak** dengan hasil **132 PASS, 0 WARNING, 0 FAIL** pada build terakhir. Uji ini mencakup jumlah baris per tabel, keunikan surrogate key, kelengkapan join antar tabel, konsistensi nilai anomali, dan kesesuaian dengan atribut `decision_status`. Setelah keempat keputusan governance ditutup, tidak ada lagi warning: seluruh aturan kontrak terpenuhi dan kontraknya bisa dibekukan untuk konsumen.

   Jejak audit memakai enam berkas di `data/audit/gold/`:

   | Berkas | Isi | Dipakai untuk |
   |---|---|---|
   | `gold_pipeline.log` | Log seluruh tahap: timestamp, status, durasi | Melacak urutan dan lama tiap tahap |
   | `gold_pipeline_runs.csv` | Satu baris per tahap per run | Statistik dan histori kegagalan |
   | `gold_validation.json` | Hasil 132 uji kontrak | Membuktikan kualitas data |
   | `gold_fingerprint.json` | sha256 file Parquet + sha256 konten stabil + penanda identik/tidak | Membuktikan idempotensi |
   | `gold_build_audit.json` | Jumlah baris, jumlah kolom, sha256, dan lama build per tabel | Melacak perubahan struktural |
   | `silver_digest.json` | sha256 per file Silver | Mendeteksi Silver berubah sehingga Gold perlu dibangun ulang |

   Konsistensi dijalankan dengan cara yang saling terkait: `silver_digest.json` mendeteksi apakah Silver berubah, `gold_fingerprint.json` membandingkan konten stabil tabel Gold dengan run sebelumnya (kolom waktu build dikecualikan, agar dua build tetap dianggap identik walau jam eksekusi berbeda), dan `gold_build_audit.json` mencatat apa yang benar-benar berubah. ID yang dipakai adalah sha256, dengan *stable content hash* yang mengecualikan kolom volatil seperti `exception_detected_at_utc`.

   ### 3.1.7 Modul Konsumsi Data

   Modul konsumsi mengubah tabel Gold menjadi layanan yang bisa dipanggil tanpa perlu tahu detail penyimpanan. Inti API Gold adalah satu fungsi murni:

   ```python
   route(method, path, params) -> (status_code, payload_dict)
   ```

   Fungsi ini sengaja dipisah dari HTTP server-nya. Secara lokal dipakai server stdlib Python (`python3 scripts/gold_api.py --serve --port 8080`), sedangkan di cloud setiap rute menjadi satu Azure Function yang memanggil fungsi `route()` yang sama persis. Dengan begitu frontend tidak pernah berubah akibat perpindahan transport, dan logika bisnis API tidak terduplikasi.

   Tiga belas rute yang tersedia mencakup `/health`, `/tables`, `/price-index`, `/price-growth`, `/price-trend`, `/city-comparison`, `/backlog`, `/housing-condition`, `/socioeconomic`, `/supply`, `/geo`, `/periods`, dan `/exceptions`. Semua bersifat *read-only*; tidak ada rute yang menulis, mengubah, atau menghapus data.

   Di atas Gold API berdiri dua layanan yang menjadi jobdesk anggota tim lain, tetapi arsitekturnya berada dalam alur yang sama:

   - **API Prediksi (Anggota 3)** — FastAPI dengan lima endpoint (`/health`, `/forecast/predict`, `/forecast/model-info`, `/forecast/monitoring`, `/forecast/retraining-cycles`) di atas model Ridge multi-horizon (`h=1`, `h=2`, `h=4`) yang dipilih lewat *expanding-window cross-validation*. Di cloud, logika ini dipanggil in-process oleh Function App yang sama, lewat `azure_gold_api/function_app.py`; adapter terpisah di `azure_prediction_api/` tidak lagi dipakai.
   - **Dashboard web (Anggota 2)** — aplikasi React + TypeScript + Vite. Varian yang disajikan di cloud ada di `frontend-public/` dengan empat tab (Ringkasan, Harga & Perkiraan, Kondisi Daerah, Cari Perumahan); varian pengembangan di `frontend/` punya lima modul (Ringkasan, Pasar, Kebijakan, Supply, Prediksi) plus modal Audit Governance. Frontend membaca Gold API dan API Prediksi secara langsung, dengan *fallback* ke bundel agregat statis saat API sedang tidak terjangkau. Di cloud frontend ini disajikan dari origin yang sama dengan kedua API, di `https://func-ihmi.azurewebsites.net/`.

   ### 3.1.8 Arsitektur Cloud Azure

   Arsitektur cloud **bukan penulisan ulang** dari pipeline lokal. Prinsip yang dipegang: **ADF adalah port dari pipeline lokal.** Script Python yang sama dijalankan di Synapse Spark; yang berubah hanya lokasi folder data. Konsekuensinya, kalau ada bug transformasi, perbaikannya selalu di `scripts/`, bukan di notebook — dan ADF tetap sinkron dengan pipeline lokal secara struktural.

   Komponen cloud yang benar-benar sudah dibuat dan terverifikasi (subscription Azure for Students, tenant `a9f1c4f7`, region `France Central`):

   | Komponen | Nama | Peran | Status terverifikasi |
   |---|---|---|---|
   | Resource Group | `rg-projectcloud` | Wadah semua sumber daya | Sudah ada |
   | Storage Account | `stgprojectcloud` | ADLS Gen2, hierarchical namespace aktif, TLS 1.2, public blob access dimatikan | Sudah ada |
   | Blob container | `bronze`, `silver`, `gold`, `audit`, `metadata`, `processed`, `synapse` | Satu container per lapis data + operasional | 7 container sudah ada |
   | Synapse Workspace | `ws-projectcloud` | Host Spark pool dan notebook | Sudah ada |
   | Spark Pool | `sparkpc` | Small, fixed 3 node, auto-pause 5 menit, Spark 3.4, Delta aktif | Sudah ada |
   | Key Vault | `kv-projectcloud` | RBAC enabled, penyimpanan secret | Sudah ada |
   | Data Factory | `adf-projectcloud` | Orkestrasi pipeline | Sudah ada |
   | Function App | `func-ihmi` | Consumption plan francecentral, melayani dashboard + API Gold + API Prediksi dari satu origin | Sudah ada dan live (2026-12-05) |
   | ADF linked service | `LS_ADLS_Bronze/Silver/Gold`, `LS_Synapse_Workspace` | Koneksi storage (MSI) dan workspace Synapse (MSI, tipe `AzureSynapseArtifacts`) | 4 sudah ter-deploy |
   | ADF pipeline | `PL_EndToEnd` | Orkestrasi end-to-end Bronze → Silver → Gold dalam satu pipeline | 1 sudah ter-deploy |
   | ADF pipeline (helper) | `PL_GoldOnly` | Menjalankan tahap Gold saja, memakai Silver yang sudah ada di ADLS. Dipakai untuk mengulang tahap Gold tanpa membayar Bronze + Silver lagi | 1 sudah ter-deploy (2026-12-05) |
   | ADF pipeline (smoke test) | `PL_SMOKE` | Menguji wiring ADF → notebook → Spark pool → ADLS | **Pernah ada dan dieksekusi 8× pada 2026-12-01, seluruhnya `Failed`.** Pipeline smoke/probe/empty beserta trigger-nya lalu dihapus; per 2026-12-04 factory hanya memuat `PL_EndToEnd` (`az datafactory pipeline show --name PL_SMOKE` → `NotFound`). Bukti: `data/audit/cloud/azure_evidence_20261201.json` |
   | ADF dataset | `DS_Bronze_Raw`, `DS_Silver_Delta`, `DS_Gold_Parquet` | Definisi himpunan data | 3 sudah ter-deploy |
   | ADF trigger | `TR_Daily_Refresh` | Penjadwalan harian pukul 02.00 WIB | Sudah ter-deploy, `runtimeState: Stopped` (dicek ulang 2026-12-05 — sengaja dimatikan untuk menekan biaya credit subscription) |
   | Synapse notebook | `nb_bronze_ingest`, `nb_bronze_verify`, `nb_silver_build`, `nb_gold_build` | Pembungkus pemanggilan script di Spark pool | 4 sudah ter-import |
   | Synapse notebook (smoke test) | `nb_smoke`, `nb_root_test` | Menguji mount container dan penemuan folder repo di node Spark | **Pernah ada, dan `nb_smoke` benar-benar dieksekusi** (Spark session `application_1796130024161_0001` dsb. tercatat di `data/audit/cloud/azure_evidence_20261201.json`). Per 2026-12-04 workspace hanya memuat 4 notebook (`nb_bronze_ingest`, `nb_bronze_verify`, `nb_silver_build`, `nb_gold_build`) |

   **Region dipilih karena batasan policy, bukan preferensi.** Azure Policy `sys.regionrestriction` pada subscription ini hanya mengizinkan lima region: `italynorth`, `germanywestcentral`, `switzerlandnorth`, `norwayeast`, dan `francecentral`. `eastasia` maupun `indonesiacentral` ditolak policy, dan kelima region yang diizinkan semuanya mendukung Synapse, Spark, Storage, dan ADF. France Central dipilih di antara lima itu sebagai yang terdekat dengan lokasi tim.

   **Pemetaan path lokal-ke-cloud.** Script Python menghitung path dari satu variabel lingkungan, `PROJECTCLOUD_DATA_ROOT`:

   ```
   Lokal                          Cloud
   <repo>/data/raw         ←→     /tmp/projectcloud/data/raw      → abfss://bronze@stgprojectcloud.dfs.core.windows.net
   <repo>/data/processed   ←→     /tmp/projectcloud/data/processed → abfss://processed@...
   <repo>/data/silver      ←→     /tmp/projectcloud/data/silver   → abfss://silver@...
   <repo>/data/gold        ←→     /tmp/projectcloud/data/gold     → abfss://gold@...
   <repo>/data/audit       ←→     /tmp/projectcloud/data/audit    → abfss://audit@...
   <repo>/data/metadata    ←→     /tmp/projectcloud/data/metadata → abfss://metadata@...
   ```

   **Container tidak di-mount; file-nya disalin.** Awalnya rancangan awal memakai `mount` FUSE lewat `synapseutils`. Kenyataannya `synapseutils` tidak pernah ada di PyPI publik dan tidak tersedia di feed Synapse, jadi `pip install synapseutils` selalu gagal — dan `az synapse spark pool update --library-requirements` yang gagal justru membuat pool berstatus `Failed`. Solusi yang dipakai sekarang: file disalin antara ADLS dan disk lokal node memakai Spark lewat *Hadoop FileSystem API* (JVM), tanpa perlu paket tambahan. Bronze yang berisi XLSX, ZIP, dan PDF tetap terbaca normal karena `openpyxl`/`pandas` membaca file lokal hasil salinan itu.

   **Empat jebakan teknis yang sudah tertangani:**
   - *Session Spark Synapse tidak bisa dipakai bareng dengan subproses.* Session Spark hanya hidup di proses notebook. Kalau pipeline memanggil skrip builder lewat `subprocess`, subproses itu membuat session sendiri dan gagal tanpa master. Silver dan Gold kini dijalankan sebagai **subproses Spark sendiri dengan mode `local`**, supaya driver dan executor berada di proses yang sama dan file yang ditulis benar-benar terlihat oleh driver.
   - *Variabel gateway PySpark harus dibuang.* Subproses mewarisi `PYSPARK_GATEWAY_PORT` dan `PYSPARK_GATEWAY_SECRET`, sehingga ia tersambung ke JVM notebook dan `SparkContext` kedua ditolak. Semua variabel berawalan `PYSPARK_` dibuang sebelum subproses dijalankan.
   - *`SPARK_HOME` dan `fs.defaultFS` bawaan node Synapse.* `pyspark` mencari `spark-submit` lewat `SPARK_HOME`; kalau kosong atau salah, JVM tidak pernah start (`FileNotFoundError: ././bin/spark-submit`).Node Synapse juga menyetel `fs.defaultFS=abfss://`, sehingga file CSV yang ditulis Spark mendarat di ADLS, bukan di `/tmp` — driver lalu melaporkan "tidak ada file csv hasil tulis". Keduanya di-override eksplisit: `SPARK_HOME=/opt/spark` dan `spark.hadoop.fs.defaultFS=file:///`.
   - *Versi pandas di node Synapse lebih lama.* Argumen `include_groups` pada `groupby.apply()` hanya ada di pandas 2.2+. Hitungan pada validator Gold ditulis ulang tanpa argumen itu agar jalan di kedua versi pandas.

   **Otorisasi memakai Managed Identity, bukan key.** Semua linked service ADF memakai MSI, sehingga tidak ada secret sama sekali di repo — aman untuk Git-sync. Yang memerlukan dua role assignment per container (bukan di seluruh subscription): Synapse workspace MSI dan ADF factory MSI masing-masing mendapat `Storage Blob Data Contributor` pada kelima container, dan ADF MSI mendapat `Key Vault Secrets User` pada `kv-projectcloud`.

   ### 3.1.9 Urutan Orkestrasi

   ```
   TR_Daily_Refresh  (harian 02.00 WIB)
     └─ PL_EndToEnd
          ├─ Download_All_Sources  → nb_bronze_ingest   (unduh 33 sumber)
          ├─ Verify_Checksum       → nb_bronze_verify   (gerbang checksum 33 file)
          ├─ Build_Silver          → nb_silver_build     (18 tabel Delta + validate_silver)
          └─ Build_Gold            → nb_gold_build       (10 tabel Parquet + 132 uji + fingerprint)
   ```

   Ketergantungan antar tahap ditegakkan eksplisit lewat `dependsOn` dengan kondisi `Succeeded`, sehingga Silver hanya jalan bila Bronze sukses, dan Gold hanya jalan bila Silver sukses. Notebook Synapse tidak memuat logika bisnis sama sekali — isinya hanya *mount* container, set environment variable, dan memanggil script. Empat notebook memuat sel bootstrap yang menarik bundle repo dari container `metadata` bila folder repo tidak ada di node, sehingga Synapse tidak wajib di-*link* ke GitHub.

   ### 3.1.10 Batas Arsitektur dan Status Eksekusi Nyata

   Arsitektur di atas adalah kondisi yang benar-benar ada, bukan rencana. Hanya saja perlu disebut dengan jujur apa yang **sudah** dan apa yang **belum**:

   | Komponen | Status terverifikasi |
   |---|---|
   | Pipeline lokal Bronze → Silver → Gold | **Berjalan dan terverifikasi.** Build terakhir menghasilkan 10 tabel Gold dengan 49.394 baris; validator 132 PASS / 0 WARNING / 0 FAIL |
   | Idempotensi pipeline | **Terbukti.** Tiga run berturut-turut: dua build ulang menghasilkan konten 10 tabel yang identik, run ketiga tanpa `--force` melewati build (SKIP) |
   | Bronze → Silver → Gold di Azure | **Berjalan dan terverifikasi per 2026-12-05.** Pada run `7cf2ff46-f07f-11f1-a1b7-105107154b0e` activity `Download_All_Sources`, `Verify_Checksum`, dan `Build_Silver` semuanya `Succeeded`; tahap Gold `Succeeded` pada run `9e62b730-f083-11f1-9c7c-105107154b0e` (pipeline `PL_GoldOnly`, memakai Silver yang sudah ada di ADLS). Isi ADLS sekarang: bronze 38 blob, processed 33, metadata 13, silver 160, gold 11 (10 tabel Parquet + 1 penanda direktori), audit 23. Bukti lengkap: `data/audit/cloud/azure_evidence_20261205.json` |
   | Trigger `TR_Daily_Refresh` | **Ter-deploy, `runtimeState: Stopped`** (dicek ulang 2026-12-05 — sengaja dimatikan untuk menekan biaya credit subscription) |
   | Azure Functions untuk API Prediksi | **Live per 2026-12-05.** Logika prediksi (`prediction_api/`) berjalan in-process di dalam Function App yang sama dengan dashboard dan API Gold, jadi tidak ada Function App kedua dan tidak ada CORS. Endpoint terverifikasi: `/api-predict/health` (model h1/h2/h4 termuat, 17 kota), `POST /api-predict/forecast/predict` (Bandung TOTAL h=1/2/4 menghasilkan indeks 111,51 / 111,73 / 112,15), `/api-predict/forecast/model-info`, `/api-predict/forecast/monitoring`, dan `/api-predict/forecast/retraining-cycles` (5 siklus) |
   | Dashboard web | **Live per 2026-12-05** di `https://func-ihmi.azurewebsites.net/`, dilayani sebagai berkas statis dari Function App yang sama. Frontend dan API satu origin, jadi browser tidak pernah kena CORS. Azure Static Web Apps tidak bisa dipakai di subscription ini: policy `sys.regionrestriction` hanya mengizinkan region francecentral, germanywestcentral, italynorth, switzerlandnorth, dan norwayeast, sedangkan region Static Web Apps yang tersedia tidak ada di daftar itu |
   | Retraining multi-siklus | **Berjalan lokal, belum terjadwal di cloud.** `ml/retraining_cycles.py` mereplay 5 siklus walk-forward (origin 2024Q3–2025Q3) dan menyimpan artefak parquet/ORC di `data/ml/retraining_cycles/`; ADF belum punya langkah retraining, dan tidak ada model yang dipromosikan otomatis |
   | Secret dan role assignment | Role assignment sudah terpasang per container untuk kedua MSI. Pembacaan secret Key Vault dari mesin lokal masih ditolak (RBAC), namun ADF tidak bergantung pada itu karena linked service-nya memakai MSI |
   | Backup blob versioning | **Tidak bisa diaktifkan** pada akun ini. Error `FeatureNotSupportedForAccount: Versioning is not supported for the account`. Terbukti empiris: akun tanpa hierarchical namespace di subscription yang sama versioning-nya berhasil. Mitigasi belum dicari |

   Celah arsitektural yang dulu terbuka soal `data/processed/` **sudah tertutup**: container `processed` kini ada di ADLS (33 blob CSV turunan) dan sudah dipetakan di `config/cloud.json`. Notebook Silver menarik container itu ke disk node sebelum pipeline dijalankan, sehingga langkah Silver yang membaca CSV turunan BPS dan backlog SP2026 punya datanya di cloud. Yang masih tersisa adalah langkah penghasil CSV itu sendiri (`parse_bps_statistics_tables.py` dan `extract_sp2026_backlog.py`) belum otomatis dijalankan di cloud — sekarang isinya diunggah dari mesin lokal, dan penjadwalannya belum dibuat.

   Batasan lain yang sudah teridentifikasi dan belum terpecahkan: ADF tidak dapat membuat linked service bertipe `AzureSynapseSpark` (ARM api-version 2018-06-01 tidak mengenal tipe tersebut), dan jalur ADF data plane ditolak token karena audience `https://datafactory.azure.net` tidak terdaftar di tenant ini. Solusi yang sudah diterapkan adalah berganti ke tipe `AzureSynapseArtifacts` dengan autentikasi MSI, dan artefak ADF sekarang berhasil ter-deploy lewat ARM `PUT` dengan urutan linked service → dataset → pipeline → trigger.

   ### 3.1.11 Retraining Walk-Forward Multi-Siklus (Anggota 3)

  MlOps di proyek ini bukan klaim belaka. `ml/retraining_cycles.py` mereplay sebuah siklus retraining berkala pada lima origin quarter berurutan (2024Q3 → 2025Q3). Aturan tiap siklus: baris latih hanya boleh memakai label yang **sudah teramati** pada origin tersebut (`period_h{h} <= origin`), evaluasi dilakukan ke depan pada baris dengan feature period sama dengan origin, dan pemilihan konfigurasi memakai *expanding-window cross-validation* di dalam baris latih siklus itu sendiri. Artefak tiap siklus ditulis terpisah dalam format **Parquet dan ORC** (`data/ml/retraining_cycles/cycle_<origin>/`), dan tidak ada satu pun siklus yang menulis ke artefak Champion.

   | Horizon | Siklus | Rata-rata MAE Challenger | Rata-rata MAE Naive Persistence | Siklus menang atas Naive |
   |---|---|---|---|---|
   | h=1 | 5 | 0.4248 | 0.4397 | 4 dari 5 |
   | h=2 | 5 | 0.7328 | 0.7810 | 2 dari 5 |
   | h=4 | 5 | 1.0954 | 1.3793 | 4 dari 5 |

   Kesimpulan yang jujur dari tabel tersebut: pada horizon pendek (h=1) dan panjang (h=4), konfigurasi yang dipilih ulang pada tiap origin menang atas *naive persistence* pada mayoritas siklus, sedangkan h=2 hanya menang pada 2 dari 5 siklus sehingga horizon itu paling rapuh. Semua model tetap berstatus Champion sampai ada persetujuan manual-promosi; status governance `gold_price_growth` sudah *approved* (`approved_contract_D4`), sehingga hambatan promosi tinggal persetujuan manusia atas hasil evaluasi, bukan keputusan kontrak data. Yang belum ada adalah penjadwalan siklus ini di cloud — ADF belum memuat langkah retraining, dan siklus produksi terhadap vintage BI baru (`2026Q4+`) menunggu rilis data berikutnya.

2. ## Alur dan Penjelasan Tiap Langkah {#alur-dan-penjelasan-tiap-langkah}

   Setiap langkah/tahap sesuai arsitektur dijelaskan runtut (input-proses-output tiap tahap jelas)  
     
   

3. ## Data {#data}

   Sumber data, cara perolehan, volume, dan struktur data dijelaskan lengkap  
     
   

4. ## Metode {#metode}

   Algoritma/pendekatan teknis yang dipakai dijelaskan dengan dasar pemilihan yang masuk akal  
     
   

5. ## Konfigurasi/Variabel/Parameter {#konfigurasi/variabel/parameter}

   Parameter, variabel, dan konfigurasi teknis didokumentasikan presisi (dapat direplikasi)  
     
     
     
     
   

   # Bab IV Hasil dan Analisis {#bab-iv-hasil-dan-analisis}

1. ## Penyajian Hasil {#penyajian-hasil}

   Data, visualisasi/dashboard, dan output ditampilkan lengkap dan mudah dibaca  
     
   

2. ## Penjelasan RQ Terjawab {#penjelasan-rq-terjawab}

   Setiap RQ dari BAB I dijawab eksplisit dengan bukti hasil yang relevan  
     
   

3. ## Analisis Hasil (Insight) {#analisis-hasil-(insight)}

   Interpretasi hasil mendalam \- bukan sekadar deskripsi angka, tapi insight & implikasinya  
     
   

   # BAB V Kesimpulan dan Saran {#bab-v-kesimpulan-dan-saran}

Bab IV sudah membahas hasil dan analisis per tahap. Bab V menutup laporan
dengan jawaban eksplisit untuk tiga Research Question, lalu mengakui
keterbatasan yang masih ada beserta arah pengembangan selanjutnya. Seluruh
angka di bawah diambil dari artefak build dan validasi terbaru
(6 Desember 2026).

## 5.1 Kesimpulan {#5-1-kesimpulan}

### 5.1.1 RQ1 - Data Engineering dan Pengelolaan Data {#5-1-1-rq1}

RQ1 terjawab dengan pipeline lakehouse yang berjalan penuh di Azure. Tiga
sumber data resmi (Bank Indonesia, BPS, dan BP Tapera) ditarik ke lapisan
Bronze sebagai berkas mentah, dikonsolidasikan ke Silver sebagai 18 tabel
Delta dengan standardisasi nama, tipe, dan satuan, lalu diturunkan ke Gold
sebagai 10 tabel Parquet yang siap pakai: 49.394 baris untuk indeks harga,
pertumbuhan, backlog, kondisi hunian, sosioekonomi, supply proyek, dan
dimensi pendukung. Pipeline lengkap sudah dieksekusi end-to-end di Azure
Data Factory pada 5 Desember 2026 (run `PL_EndToEnd` untuk Bronze dan
Silver, run `PL_GoldOnly` untuk Gold), dan seluruh lapisan Gold di ADLS
Gen2 diperbarui pada 6 Desember 2026 setelah perbaikan pemetaan geografi.

Kualitas data dijaga oleh validasi otomatis, bukan pemeriksaan manual
saja. Validator Gold menjalankan 132 aturan pada build terakhir dengan
hasil 132 PASS, 0 WARNING, dan 0 FAIL; keempat keputusan governance
(D1-f, D2, D3/D3-g, D4) sudah ditandatangani manusia pada 7 Desember 2026,
sehingga tidak ada lagi warning yang tersisa, dan itu pun bukan karena
kerusakan data. Setiap tabel Silver dan Gold memiliki sidik jari sha256
per berkas sehingga build ulang bisa dibandingkan, dan uji regresi menjaga
agar transformasi tidak mengubah hasil secara diam-diam. Temuan audit
penting juga tertangani di akarnya: 461 proyek Kepulauan Riau tercatat
memakai `province_code` Riau, dan setelah pemetaan Tapera diperbaiki serta
Gold mengambil kode provinsi dari `dim_geo` (pemetaan resmi BPS), dua
aturan validator baru (`T-SPL-19` dan `T-SPL-20`) menjaga nilai itu tetap
benar.

### 5.1.2 RQ2 - Analisis Indikator Pasar Perumahan {#5-1-2-rq2}

RQ2 terjawab lewat tabel Gold yang menormalisasi indikator dari tiga sumber
menjadi basis perbandingan yang sama. Indeks harga properti residensial
Bank Indonesia tersedia untuk 17 kota dari 2022Q3 sampai 2026Q3 dalam skala
indeks 2018 = 100, sehingga tren, pertumbuhan kuartalan, dan pertumbuhan
tahunan bisa dibandingkan antarwaktu maupun antarkota. Backlog,
kondisi hunian, dan data sosioekonomi dilengkapi untuk 38 provinsi. Dari
data ini terlihat pola yang jelas: kota di luar Jawa, seperti Pontianak,
Pekanbaru, dan Medan, mencatat kenaikan indeks lebih tinggi dibanding
Surabaya, sementara wilayah dengan pendapatan tinggi relatif lebih banyak
warga yang menghadap masalah kedua, yaitu kelayakan huni dan sanitasi,
bukan kepemilikan rumah. Cakupan supply juga terlihat lengkap: 34.470
proyek perumahan Tapera dengan penanda status terbaru dan event terbaru
dipisahkan, agar data lama tidak salah dibaca sebagai data mutakhir.

### 5.1.3 RQ3 - Integrasi dan Penyajian Informasi Analitik {#5-1-3-rq3}

RQ3 dijawab dengan penyajian yang benar-benar hidup di cloud. Dashboard
publik, Gold API, dan Prediction API dilayani satu Azure Function App
(`func-ihmi`) pada satu origin, sehingga tidak ada masalah lintas domain
dan badge "Data & AI Live" di tampilan dapat dipercaya. Dashboard
menyediakan empat tab - ringkasan, harga dan perkiraan, kondisi daerah,
serta pencarian perumahan - untuk 38 provinsi dan 514 kabupaten/kota, dan
seluruh grafik sumbernya diambil dari API Gold, bukan angka yang ditulis
manual.

Lapisan prediksi memakai model Ridge untuk horizon satu, dua, dan empat
kuartalan, dipilih lewat expanding-window cross validation dengan data
pelatihan saja, lalu dievaluasi pada 116 sampai 126 titik uji per horizon.
Pada horizon dua dan empat, model lebih baik daripada baseline naive
(MAE 0,741 berbanding 0,773, dan 0,983 berbanding 1,306); pada horizon
satu, model lebih baik pada metrik RMSE tetapi belum pada MAE. Retraining
berjalan sebagai lima siklus walk-forward yang diaudit ulang, tanpa
auto-promosi: kandidat hanya dianggap layak bila kinerjanya lebih baik
dari naive, dan pergantian champion tetap menunggu persetujuan manusia.
Setiap respons prediksi menyertakan provenance - `forecast_period`,
`source_period`, dan penanda data yang sudah usang - sehingga angka yang
ditampilkan selalu bisa ditelusuri ke periode asalnya.

## 5.2 Limitasi dan Saran Pengembangan {#5-2-limitasi-dan-saran-pengembangan}

### 5.2.1 Limitasi {#5-2-1-limitasi}

1. **Cakupan harga tidak simetris.** Indeks harga hanya mencakup 17 kota
   BI, sedangkan backlog, kondisi, dan supply mencakup 38 provinsi.
   Analisis harga belum bisa diperluas tanpa sumber baru.
2. **Kontrak inti Gold sudah dibekukan, tetapi beberapa butir turunannya
   masih terbuka.** D-14 (cakupan `gold_supply_project_event`) tetap
   PROPOSED dan evaluasi SUP-002/SUP-003 tetap OPEN, jadi belum semua
   keputusan governance di proyek ini yang tertutup.
3. **Model belum optimal pada horizon satu.** MAE h=1 (0,497) masih di atas
   naive (0,465); unggul baru pada RMSE.
4. **Pipeline ADF tidak bisa dipicu dari CLI pada subscription ini.** Run
   harus dijalankan manual dari ADF portal, dan trigger harian tetap
   `Stopped` demi menekan biaya runtime Spark.
5. **Baseline regresi Silver masih usang** pasca-remediasi geografi
   (CACM), sehingga satu dari 17 uji regresi masih gagal. Penyebabnya
   baseline lama, bukan data yang salah.
6. **Tabel event Tapera besar** (sekitar 1,1 juta baris event) dan
   maknanya "event", bukan "stok", sehingga penjumlahan langsung akan
   menghasilkan angka yang salah. Gold sudah memisahkan event dari state
   terbaru.
7. **Cloud dibatasi satu akun** dengan pagu biaya subscription, jadi
   jadwal otomatis, retraining terjadwal, dan feature store bersama belum
   diaktifkan.

### 5.2.2 Saran Pengembangan {#5-2-2-saran-pengembangan}

1. **Tutup butir governance yang masih terbuka** (D-14 dan SUP-002/SUP-003),
   supaya keputusan kontrak proyek ini benar-benar habis dan tidak ada
   lagi butir yang menggantung.
2. **Automasi run ADF** lewat jalur portal atau API yang memang bekerja di
   tenant ini, dan aktifkan jadwal harian setelah biaya disetujui.
   Langkah penghasil CSV `processed` (workbook BPS dan backlog SP2026)
   sebaiknya ikut otomatis, bukan diunggah manual.
3. **Perluas cakupan model** di luar 17 kota BI dan uji model per
   kelompok wilayah, karena pola kenaikan di luar Jawa berbeda dari Jawa.
4. **Jadwalkan retraining terhadap vintage BI baru** (2026Q4 dan
   seterusnya) dengan ambang evaluasi yang tetap dan persetujuan manual
   sebelum promosi model.
5. **Perbarui baseline regresi** dan tambahkan pemantauan drift berkala
   dengan ambang yang jelas, supaya regresi data terdeteksi sebelum masuk
   dashboard.
6. **Kelola biaya sebagai fitur**: auto-pause Spark pool, alert anggaran
   Azure, dan feature store bersama yang dipakai lintas anggota tim.

# Referensi {#referensi}

1. Armbrust, M., Das, T., Sun, L., Yavuz, B., Zhu, S., Murthy, M., Torres, J., van Hovell, H., Ionescu, A., Łuszczak, A., Świtakowski, M., Szafrański, M., Li, X., Ueshin, T., Mokhtar, M., Boncz, P., Ghodsi, A., Paranjpye, S., Senster, P., … Zaharia, M. (2020). Delta Lake: High-performance ACID table storage over cloud object stores. Proceedings of the VLDB Endowment, 13(12), 3411–3424. https://doi.org/10.14778/3415478.3415560
2. Armbrust, M., Ghodsi, A., Xin, R., & Zaharia, M. (2021). Lakehouse: A new generation of open platforms that unify data warehousing and advanced analytics. Proceedings of the 11th Conference on Innovative Data Systems Research (CIDR '21). https://mail.vldb.org/cidrdb/papers/2021/cidr2021_paper17.pdf
3. Badan Pengelola Tabungan Perumahan Rakyat (BP Tapera). (2026). Portal Data Terbuka BP Tapera (Dataset Supply Perumahan SUP-001–SUP-007). BP Tapera.
4. Badan Pusat Statistik. (2025). Indeks Harga Properti Perumahan 2025 (Nomor Katalog 7102059). Badan Pusat Statistik.
5. Badan Pusat Statistik. (2026). Statistik Perumahan 2026 (Nomor Katalog 3303002). Badan Pusat Statistik.
6. Bank Indonesia. (2026). Survei Harga Properti Residensial triwulan III 2026. https://www.bi.go.id/id/publikasi/laporan/Documents/SHPR_Tw_III_2026.pdf
7. Batini, C., Cappiello, C., Francalanci, C., & Maurino, A. (2009). Methodologies for data quality assessment and improvement. ACM Computing Surveys, 41(3), 1–52. https://doi.org/10.1145/1541880.1541883
8. Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32. https://doi.org/10.1023/A:1010933404324
9. Databricks. (n.d.). What is the medallion lakehouse architecture? https://docs.databricks.com/aws/en/lakehouse/medallion
10. Few, S. (2006). Information dashboard design: The effective visual communication of data. O'Reilly Media.
11. Fielding, R. T. (2000). Architectural styles and the design of network-based software architectures [Doctoral dissertation, University of California, Irvine].
12. Foidl, H., Golendukhina, V., Ramler, R., & Felderer, M. (2024). Data pipeline quality: Influencing factors, root causes of data-related issues, and processing problem areas for developers. Journal of Systems and Software, 207, Article 111855. https://doi.org/10.1016/j.jss.2023.111855
13. Hai, R., Koutras, C., Quix, C., & Jarke, M. (2023). Data lakes: A survey of functions and systems. IEEE Transactions on Knowledge and Data Engineering, 35(12), 12571–12590. https://doi.org/10.1109/TKDE.2023.3270101
14. Hyndman, R. J., & Athanasopoulos, G. (2021). Forecasting: Principles and practice (3rd ed.). OTexts. https://otexts.com/fpp3/
15. Kreuzberger, D., Kühl, N., & Hirschl, S. (2023). Machine learning operations (MLOps): Overview, definition, and architecture. IEEE Access, 11, 31866–31879. https://doi.org/10.1109/ACCESS.2023.3262138
16. Microsoft. (2026). Azure Data Lake Storage Gen2, Azure Data Factory, and Azure Functions documentation. Microsoft Learn. https://learn.microsoft.com/en-us/azure/
17. Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.
18. Peng, R. D. (2011). Reproducible research in computational science. Science, 334(6060), 1226–1227. https://doi.org/10.1126/science.1213847
19. Reis, J., & Housley, M. (2022). Fundamentals of data engineering: Plan and build robust data systems. O'Reilly Media.
20. Sari, B. W., & Prabowo, D. (2025). Analisis perbandingan prediksi harga rumah dengan Random Forest, Gradient Boosting, dan XGBoost. Intellect: Indonesian Journal of Learning and Technological Innovation, 4(1), 42–51. https://doi.org/10.57255/intellect.v4i1.1385
21. Siddiqi, N. (2017). Intelligent credit scoring: Building and implementing better credit risk scorecards (2nd ed.). Wiley.
22. Wang, R. Y., & Strong, D. M. (1996). Beyond accuracy: What data quality means to data consumers. Journal of Management Information Systems, 12(4), 5–33. https://doi.org/10.1080/07421222.1996.11518099
23. Zaharia, M., Xin, R. S., Wendell, P., Das, T., Armbrust, M., Dave, A., Meng, X., Rosen, J., Venkataraman, S., Franklin, M. J., Ghodsi, A., Gonzalez, J., Shenker, S., & Stoica, I. (2016). Apache Spark: A unified engine for big data processing. Communications of the ACM, 59(11), 56–65. https://doi.org/10.1145/2934664
24. Zeng, X., Hui, Y., Shen, J., Pavlo, A., McKinney, W., & Zhang, H. (2023). An empirical evaluation of columnar storage formats. Proceedings of the VLDB Endowment, 17(2), 148–161. https://doi.org/10.14778/3626292.3626298
25. Zou, H., & Hastie, T. (2005). Regularization and variable selection via the elastic net. Journal of the Royal Statistical Society: Series B (Statistical Methodology), 67(2), 301–320. https://doi.org/10.1111/j.1467-9868.2005.00503.x

# Lampiran {#lampiran}

## Lampiran A - Daftar Tabel Gold {#lampiran-a-daftar-tabel-gold}

| Tabel Gold | Isi | Baris |
|---|---|---|
| `gold_price_index` | Indeks harga properti residensial per kota dan tipe rumah | 2.680 |
| `gold_price_growth` | Pertumbuhan indeks kuartalan dan tahunan | 4.864 |
| `gold_housing_backlog` | Backlog kepemilikan rumah dan backlog perbaikan bangunan | 2.212 |
| `gold_housing_condition` | Kondisi hunian dan kelayakan bangunan | 1.148 |
| `gold_socioeconomic` | Data sosial ekonomi sebagai konteks wilayah | 623 |
| `gold_supply_project_latest` | Proyek Tapera terbaru beserta status terkini | 34.470 |
| `gold_geography_exceptions` | Kasus geografi yang perlu perhatian manual | 13 |
| `dim_geo` | Peta wilayah resmi BPS beserta kode provinsi | 3.235 |
| `dim_period` | Periode waktu baku (tahun dan kuartal) | 117 |
| `dim_wilayah_successor` | Pergantian nama wilayah antar periode | 32 |

Total 49.394 baris pada 10 tabel.

## Lampiran B - Artefak Teknis {#lampiran-b-artefak-teknis}

| Artefak | Lokasi | Isi |
|---|---|---|
| Pipeline Silver | `scripts/run_silver_pipeline.py` | Build Silver dari Bronze |
| Pipeline Gold | `scripts/run_gold_pipeline.py` | Build Gold dan validasi |
| Validator Gold | `scripts/validate_gold.py` | 132 aturan kualitas |
| API Gold | `scripts/gold_api.py` | 13 endpoint data |
| API Prediksi | `prediction_api/` | Health, prediksi, monitoring, siklus retraining |
| Dashboard publik | `frontend-public/` | Empat tab, dibangun dengan Vite |
| Deploy web | `scripts/deploy_function_app.py` | Paket dan zipdeploy ke Kudu |
| Bukti cloud | `data/audit/cloud/azure_evidence_20261206.json` | Isi ADLS, konfigurasi, bukti run |
| Dokumen arsitektur | `docs/cloud_architecture.md` | Arsitektur dan jebakan deploy |
| Checklist demo | `scripts/demo_rehearsal.py` | 28 pemeriksaan endpoint live |

## Lampiran C - Cara Menjalankan Ulang Validasi {#lampiran-c-cara-menjalankan-ulang-validasi}

```bash
python3 scripts/run_gold_pipeline.py --stages gold validate --force
python3 scripts/demo_rehearsal.py --base https://func-ihmi.azurewebsites.net
pytest -q
```
