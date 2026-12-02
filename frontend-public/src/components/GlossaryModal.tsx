import { BookOpen, X } from 'lucide-react'

interface Props {
  open: boolean
  onClose: () => void
}

const TERMS: Array<{ term: string; plain: string; example: string }> = [
  {
    term: 'Indeks Harga (Patokan 2018 = 100)',
    plain:
      'Angka pengukur seberapa besar harga rumah baru berubah dibandingkan rata-rata tahun 2018. Ini BUKAN harga dalam Rupiah, melainkan persentase kenaikan relatif.',
    example:
      'Contoh: Indeks 111 artinya harga rumah baru saat ini sekitar 11% lebih mahal dibandingkan tahun 2018.',
  },
  {
    term: 'Kenaikan 1 Tahun Terakhir (YoY)',
    plain:
      'Perbandingan harga rumah di triwulan sekarang dengan triwulan yang sama tahun lalu (misalnya Triwulan 3 2026 vs Triwulan 3 2025).',
    example:
      'Contoh: +3,6% berarti harga naik 3,6% dalam setahun terakhir.',
  },
  {
    term: 'Belum Punya Rumah Sendiri (Backlog 1)',
    plain:
      'Keluarga yang belum memiliki rumah milik sendiri — saat ini masih mengontrak, menyewa, atau menumpang di rumah keluarga lain.',
    example:
      'Nasional: sekitar 12 dari 100 keluarga (~10 juta keluarga). Banyak terjadi di kota besar karena harga rumah tinggi.',
  },
  {
    term: 'Rumah Belum Layak Huni (Backlog 2)',
    plain:
      'Keluarga yang sudah tinggal di suatu rumah, namun bangunan, luas lantai, akses air minum, atau sanitasinya belum memenuhi standar layak huni BPS.',
    example:
      'Penting: Angka ini TIDAK dijumlahkan dengan "Belum Punya Rumah", karena keduanya adalah dua masalah yang berbeda.',
  },
  {
    term: 'Data Baru vs Data Lama (Tapera)',
    plain:
      'Daftar proyek perumahan Tapera mencatat status terakhir yang dilaporkan pengembang. "Data Baru" berarti diperbarui dalam 12 bulan terakhir, sedangkan "Data Lama" sudah lebih dari 1 tahun tidak diperbarui.',
    example:
      'Karena sebagian proyek belum diperbarui, daftar Tapera adalah informasi proyek tercatat — bukan jaminan stok rumah yang pasti masih tersedia.',
  },
  {
    term: 'Perkiraan AI (3, 6, 12 Bulan)',
    plain:
      'Ramalan arah pergerakan indeks harga dari model Machine Learning (Ridge Regression) yang dilatih dari pola data resmi Bank Indonesia.',
    example:
      'Digunakan sebagai gambaran tren ke depan, bukan patokan harga transaksi resmi pengembang.',
  },
]

export function GlossaryModal({ open, onClose }: Props) {
  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="max-h-[88vh] w-full max-w-2xl overflow-hidden rounded-2xl bg-white shadow-2xl border border-slate-200 flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 bg-blue-950 px-6 py-4 text-white">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/15">
              <BookOpen className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-bold">Kamus Cepat Istilah Perumahan</h2>
              <p className="text-xs text-blue-200">
                Penjelasan sederhana agar mudah memahami seluruh grafik & angka
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-blue-100 hover:bg-white/15 transition"
            aria-label="Tutup kamus"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="overflow-y-auto p-6 space-y-4">
          {TERMS.map((item) => (
            <div
              key={item.term}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
            >
              <h3 className="text-sm font-bold text-blue-950">{item.term}</h3>
              <p className="mt-1 text-sm text-slate-700 leading-relaxed">{item.plain}</p>
              <p className="mt-2 rounded-lg bg-white px-3 py-2 text-xs text-slate-600 border border-slate-200/80">
                {item.example}
              </p>
            </div>
          ))}
        </div>

        <div className="border-t border-slate-200 bg-slate-50 px-6 py-3 flex items-center justify-between">
          <span className="text-xs text-slate-500">
            Sumber data resmi: Bank Indonesia (SHPR), BPS (Susenas), dan BP Tapera
          </span>
          <button
            onClick={onClose}
            className="rounded-lg bg-blue-900 px-4 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 transition"
          >
            Mengerti
          </button>
        </div>
      </div>
    </div>
  )
}
