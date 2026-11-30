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

[2\.6 Sintesis Tinjauan Pustaka dan Keterkaitannya dengan Research Question	10](#2-6-sintesis-tinjauan-pustaka-dan-keterkaitannya-dan-research-question)

[2\.7 Relevansi dan Kekinian Sumber	11](#2-7-relevansi-dan-kekinian-sumber)

[2\.8 Kedalaman Sintesis	11](#2-8-kedalaman-sintesis)

[2\.9 Keterkaitan dengan Gap dan Research Question	12](#2-9-keterkaitan-dan-gap-dan-research-question)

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

[**BAB V Kesimpulan	8**](#bab-v-kesimpulan)

[1\. Kesimpulan	8](#kesimpulan)

[2\. Limitasi	8](#limitasi)

[**Referensi	9**](#referensi)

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

## 2.6 Sintesis Tinjauan Pustaka dan Keterkaitannya dengan Research Question {#2-6-sintesis-tinjauan-pustaka-dan-keterkaitannya-dengan-research-question}

Tinjauan pustaka pada bagian-bagian sebelumnya saling menyambung. Indikator pasar perumahan punya definisi, satuan, dan cakupan yang berbeda satu sama lain, sehingga integrasi data menuntut penyesuaian struktur, periode, dan wilayah sebelum tabelnya bisa dibaca berdampingan.

Dari sisi pengelolaan data, pendekatan Data Engineering dan arsitektur Lakehouse memberi landasan untuk mengolah data secara bertahap. Medallion Architecture menata data mulai dari bentuk mentah pada Bronze, data yang sudah dibersihkan dan distandardisasi pada Silver, sampai data siap analisis pada Gold. PySpark, Delta Lake, dan Parquet mendukung transformasi serta pengelolaan tabel di sepanjang jalur itu.

Data pada lapisan Gold kemudian dipakai untuk analisis deskriptif dan penyajian lewat API serta dashboard. Analisisnya terfokus pada pengamatan perkembangan indeks, perbandingan antarwilayah dan tipe rumah, serta penyajian indikator pendukung. Validasi, reproducibility, dan idempotency dipakai untuk memastikan proses pengolahan berjalan konsisten.

Keterkaitan tinjauan pustaka dengan pertanyaan penelitian dirangkum berikut ini.

| Research Question | Landasan teori yang mendukung | Penerapan dalam proyek |
|---|---|---|
| RQ1 - Data Engineering dan pengelolaan data | Integrasi data multi-sumber, Data Engineering, Data Pipeline, ETL/ELT, Data Quality, Data Lakehouse, Medallion Architecture, Delta Lake, dan Parquet | Pembangunan pipeline Bronze, Silver, dan Gold beserta validasi kualitas dan konsistensi data |
| RQ2 - Analisis indikator pasar perumahan | Pasar perumahan, IHPR, pertumbuhan indeks, *housing backlog*, kondisi perumahan, informasi proyek, data sosial ekonomi, dan analisis deskriptif | Analisis tren indeks, perbandingan wilayah dan tipe rumah, serta penyajian indikator pendukung |
| RQ3 - Integrasi dan penyajian informasi analitik | API, dashboard, visualisasi data, dan evaluasi sistem | Penyediaan data Gold melalui API dan penyajian informasi dalam dashboard interaktif |

## 2.7 Relevansi dan Kekinian Sumber {#2-7-relevansi-dan-kekinian-sumber}

Tinjauan pustaka ini bertumpu pada dua lapis sumber. Lapis pertama adalah dokumen resmi lembaga yang jadi sumber data proyek ini, yaitu publikasi Survei Harga Properti Residensial dan IHPR Primer dari Bank Indonesia, publikasi StatPer 2026 beserta tabel statistik kondisi perumahan dari BPS, dan dataset SUP-001 sampai SUP-007 dari BP Tapera. Vintase data yang dipakai pada pipeline adalah SHPR 2025Q3 dan 2026Q3, StatPer 2026, IHPP 2025, serta data supply Tapera per Juli 2026.

Lapis kedua adalah literatur konsep yang dipakai untuk membingkai pendekatan teknis, mencakup definisi dan praktik data engineering, pipeline, ETL/ELT, kualitas data, arsitektur lakehouse, medallion architecture, Delta Lake, format Parquet, pemrosesan batch, API, dan dashboard. Bagian 2.1 sampai 2.6 memakai literatur ini sebagai landasan, bukan sebagai temuan empiris baru.

Pilihan sumber itu mengikuti dua syarat. Pertama, sumber harus berasal dari lembaga resmi supaya definisi dan cakupan datanya bisa ditelusuri. Kedua, literatur konsep harus menjelaskan alasan pemilihan tiap konsep, sehingga landasan teori pada bab ini bisa ditelusuri ke sumber yang sama dengan implementasi pada Bab III.

## 2.8 Kedalaman Sintesis {#2-8-kedalaman-sintesis}

Tinjauan pustaka pada bab ini menyusun satu argumen, bukan daftar ringkasan sumber. Argumen itu bergerak dari definisi indikator, ke cara mengolah dan menggabungkannya, lalu ke cara menguji hasilnya.

Tahap pertama, tiap indikator pasar punya definisi, satuan, dan cakupan yang berbeda. Integrasi data karena itu menuntut penyesuaian struktur, periode, dan wilayah lebih dulu. Tahap kedua, arsitektur lakehouse menyediakan tempat penyesuaian itu. Lapisan Bronze, Silver, dan Gold memisahkan data mentah dari data yang sudah terolah. Setiap transformasi punya jejak di lapisan itu. Tahap ketiga, data Gold diuji lewat validasi, reproducibility, dan idempotency. Pengujian itu menjawab dua pertanyaan. Apakah keluaran pipeline memenuhi aturan yang ditetapkan. Apakah pipeline itu bisa dijalankan ulang dengan hasil sama.

Urutan argumentasi itu menentukan urutan implementasi pada proyek. Akuisisi dan pembersihan mendahului standardisasi wilayah dan periode. Standardisasi mendahului pembentukan tabel Gold. Tabel Gold mendahului penyajian lewat API dan dashboard.

## 2.9 Keterkaitan dengan Gap dan Research Question {#2-9-keterkaitan-dengan-gap-dan-research-question}

Tiga kesenjangan pada Bab I punya landasan teori yang sama-sama dibahas di bab ini. Keterkaitan itu dirangkum berikut.

| Kesenjangan pada Bab I | Landasan teori pada Bab II | Research Question yang menjawab |
|---|---|---|
| Integrasi informasi pasar perumahan dari sumber yang berbeda | 2.1.1 Pasar Perumahan, 2.1.2 IHPR, 2.1.3 Housing Backlog, 2.1.4 Kondisi Perumahan, 2.1.5 Informasi Proyek Perumahan, 2.1.6 Data Sosial Ekonomi, 2.2.1 Integrasi Data Multi-Sumber | RQ1 dan RQ2 |
| Pengelolaan dan standardisasi data yang konsisten dan bisa ditelusuri | 2.2.2 Data Engineering, 2.2.3 Data Pipeline, 2.2.4 ETL dan ELT, 2.2.5 Data Quality, 2.2.6 Data Cleaning dan Standardisasi, 2.3.1 sampai 2.3.5 Data Lakehouse Architecture, 2.4.1 sampai 2.4.3 teknologi pengolahan | RQ1 |
| Penyajian informasi analitik yang terintegrasi | 2.4.4 Analisis Deskriptif dan Deret Waktu, 2.4.5 API, 2.4.6 Dashboard, 2.5.1 Validasi Data, 2.5.2 Reproducibility dan Idempotency | RQ2 dan RQ3 |

Tiap baris menunjukkan arah yang sama. Konsep di bab kedua dipakai untuk menjelaskan kenapa gap di bab pertama muncul. Konsep itu juga jadi dasar penerapan pada bab metodologi dan hasil.

# BAB III Metodologi {#bab-iii-metodologi}

1. ## Arsitektur Modul {#arsitektur-modul}

   Diagram arsitektur end-to-end lengkap & tiap komponen dijelaskan fungsinya  
     
   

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
     
   

   # BAB V Kesimpulan {#bab-v-kesimpulan}

1. ## Kesimpulan {#kesimpulan}

   Menyimpulkan seluruh RQ secara eksplisit dan konsisten dengan hasil BAB IV  
     
   

2. ## Limitasi {#limitasi}

   Keterbatasan penelitian/proyek diakui jujur, disertai arah pengembangan lanjutan  
     
   

   # Referensi {#referensi}

   Minimal 15 referensi (diutamakan jurnal/paper terindeks kredibel), relevan dan konsisten format sitasinya  
     
     
   

   # Lampiran {#lampiran}

   