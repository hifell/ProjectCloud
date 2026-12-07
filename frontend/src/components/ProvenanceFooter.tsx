import { ShieldCheck, Database, Info } from 'lucide-react'

export function ProvenanceFooter() {
  return (
    <footer className="mt-8 bg-white border border-slate-200 rounded-2xl p-5 text-xs text-slate-600">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2 font-semibold text-slate-800">
          <ShieldCheck className="w-4 h-4 text-emerald-600" />
          <span>Atribusi Sumber Data & Kepatuhan Tata Kelola (Gold Layer)</span>
        </div>
        <div className="flex items-center gap-2 text-[11px] text-slate-500">
          <Database className="w-3.5 h-3.5" />
          <span>Validator Kontrak: 132 PASS · 0 WARNING · 0 FAIL</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-3">
        <div>
          <p className="font-semibold text-slate-700">Bank Indonesia (SHPR / IHPR Primer)</p>
          <p className="text-slate-500 mt-0.5 leading-relaxed">
            Indeks Harga Properti Residensial Primer, vintage 2025Q3 & 2026Q3, basis 2018=100
            (bukan harga nominal rupiah; indeks tidak additive antar kota).
          </p>
        </div>
        <div>
          <p className="font-semibold text-slate-700">Badan Pusat Statistik (BPS)</p>
          <p className="text-slate-500 mt-0.5 leading-relaxed">
            Statistik Perumahan 2026 (Backlog 1 & 2 terpisah) & Tabel Statistik Kondisi Hunian
            (2025) serta Sosioekonomi (Pengeluaran 2026; Kepemilikan 2023).
          </p>
        </div>
        <div>
          <p className="font-semibold text-slate-700">BP Tapera (SUP-001 · CC-BY-4.0)</p>
          <p className="text-slate-500 mt-0.5 leading-relaxed">
            Status terakhir tercatat per proyek (is_stock_snapshot=false). Bukan stok rumah
            tersedia dan tidak boleh digabung dengan backlog rumah tangga.
          </p>
        </div>
      </div>

      <div className="mt-3 pt-3 border-t border-slate-100 flex items-start gap-2 text-[11px] text-slate-500">
        <Info className="w-3.5 h-3.5 text-amber-500 shrink-0 mt-0.5" />
        <span>
          Status Governance: seluruh tabel Gold bertanda <code>approved_contract_*</code> —
          keputusan D1, D1-f, D2, D3/D3-g, dan D4 disetujui manusia pada 7 Desember 2026,
          sehingga validator kontrak berjalan 132 aturan tanpa WARNING.
        </span>
      </div>
    </footer>
  )
}
