import { X, ShieldAlert, CheckCircle2, AlertTriangle, Ban } from 'lucide-react'
import type { DashboardBundle } from '../types/housing'
import { fmtInt } from '../utils/format'

interface GovernanceModalProps {
  open: boolean
  onClose: () => void
  bundle: DashboardBundle
}

const FORBIDDEN_KPIS = [
  'Harga rumah nominal dalam Rupiah (Rp/m² atau Rp/unit) — data sumber hanya indeks 2018=100.',
  'Rata-rata atau jumlah index_value antar kota — indeks tidak bersifat additive.',
  'Pertumbuhan harga nasional dari gold_price_growth — seri NASIONAL tidak tersedia di tabel growth.',
  'Penjumlahan Backlog 1 + Backlog 2 atau mengubah 36 baris NULL menjadi 0.',
  'Menyebut rekaman proyek Tapera sebagai "Stok / Unit Belum Terjual" atau membagi Backlog ÷ Tapera.',
  'Menggabungkan dua vintage (2025Q3 & 2026Q3) dalam satu grafik tanpa filter.',
]

export function GovernanceModal({ open, onClose, bundle }: GovernanceModalProps) {
  if (!open) return null

  const { validation_summary, tables, exceptions } = bundle.governance

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-xs p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 max-w-4xl w-full max-h-[88vh] flex flex-col overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-200 bg-slate-50">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="w-5 h-5 text-indigo-600" />
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Audit Tata Kelola Data & Karantina (Gold Layer)
              </h2>
              <p className="text-xs text-slate-500">
                Status validasi kontrak, decision_status per tabel, dan 13 kelompok pengecualian geografi
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg text-slate-500 hover:bg-slate-200/70 hover:text-slate-800 transition-colors cursor-pointer"
            aria-label="Tutup modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-6">
          {/* Validation Summary */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5">
              <div className="text-xs font-medium text-emerald-700">Kontrak PASS</div>
              <div className="text-2xl font-bold text-emerald-900 tabular-nums mt-0.5">
                {validation_summary.passed}
              </div>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5">
              <div className="text-xs font-medium text-amber-700">WARNING (Provisional)</div>
              <div className="text-2xl font-bold text-amber-900 tabular-nums mt-0.5">
                {validation_summary.warnings}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <div className="text-xs font-medium text-slate-600">SKIPPED</div>
              <div className="text-2xl font-bold text-slate-900 tabular-nums mt-0.5">
                {validation_summary.skipped}
              </div>
            </div>
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5">
              <div className="text-xs font-medium text-emerald-700">FAIL</div>
              <div className="text-2xl font-bold text-emerald-900 tabular-nums mt-0.5">
                {validation_summary.failed}
              </div>
            </div>
          </div>

          {/* Forbidden KPI Guardrails */}
          <div className="rounded-xl border border-rose-200 bg-rose-50/70 p-4">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-800 mb-2">
              <Ban className="w-4 h-4" />
              <span>Pagar Kepatuhan KPI Terlarang (Diterapkan di Dashboard Ini)</span>
            </div>
            <ul className="space-y-1.5 text-xs text-rose-900 list-disc pl-5">
              {FORBIDDEN_KPIS.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>

          {/* 10 Tables Status */}
          <div>
            <h3 className="text-sm font-bold text-slate-900 mb-2.5">
              Status 10 Tabel Gold Parquet
            </h3>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-3.5 py-2.5 font-semibold">Tabel</th>
                    <th className="px-3.5 py-2.5 font-semibold text-right">Baris</th>
                    <th className="px-3.5 py-2.5 font-semibold">Sumber</th>
                    <th className="px-3.5 py-2.5 font-semibold">Decision Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {tables.map((t) => {
                    const approved = t.decision_status.startsWith('approved')
                    return (
                      <tr key={t.table} className="hover:bg-slate-50/80">
                        <td className="px-3.5 py-2 font-mono font-medium text-slate-800">
                          {t.table}
                        </td>
                        <td className="px-3.5 py-2 text-right tabular-nums text-slate-700">
                          {fmtInt(t.rows)}
                        </td>
                        <td className="px-3.5 py-2 text-slate-600">{t.source}</td>
                        <td className="px-3.5 py-2">
                          <span
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium ${
                              approved
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-amber-50 text-amber-700 border border-amber-200'
                            }`}
                          >
                            {approved ? (
                              <CheckCircle2 className="w-3 h-3" />
                            ) : (
                              <AlertTriangle className="w-3 h-3" />
                            )}
                            {t.decision_status}
                          </span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* 13 Geography Exceptions */}
          <div>
            <h3 className="text-sm font-bold text-slate-900 mb-2.5">
              Karantina Pengecualian Geografi & Anomali (`gold_geography_exceptions` — {exceptions.length} Kelompok)
            </h3>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-3 py-2 font-semibold">Tabel Sumber</th>
                    <th className="px-3 py-2 font-semibold">Jenis Exception</th>
                    <th className="px-3 py-2 font-semibold">Wilayah / Label</th>
                    <th className="px-3 py-2 font-semibold text-right">Baris</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {exceptions.map((e, i) => (
                    <tr key={`${e.source_table}-${e.raw_region_name}-${i}`} className="hover:bg-slate-50/80">
                      <td className="px-3 py-2 font-mono text-[11px] text-slate-700">
                        {e.source_table}
                      </td>
                      <td className="px-3 py-2 text-slate-700">{e.exception_type}</td>
                      <td className="px-3 py-2 font-medium text-slate-900">{e.raw_region_name}</td>
                      <td className="px-3 py-2 text-right tabular-nums font-semibold text-slate-800">
                        {fmtInt(e.affected_row_count)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
