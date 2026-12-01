import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, Building2, CheckCircle2, Clock, Users } from 'lucide-react'
import type { DashboardBundle, SupplyProjectRow } from '../types/housing'
import { fetchSupplyProjectsDrilldown } from '../services/api'
import { fmtInt, fmtPct } from '../utils/format'
import { KpiCard } from '../components/KpiCard'

interface SupplyPageProps {
  bundle: DashboardBundle
  goldOnline: boolean
}

export function SupplyPage({ bundle, goldOnline }: SupplyPageProps) {
  const { summary, by_province, by_state_year, by_asosiasi, top15_developers } = bundle.supply

  const [selectedProvCode, setSelectedProvCode] = useState<string>('32')
  const [tipeFilter, setTipeFilter] = useState<string>('ALL')
  const [freshOnly, setFreshOnly] = useState<boolean>(false)
  const [projects, setProjects] = useState<SupplyProjectRow[]>([])
  const [totalMatched, setTotalMatched] = useState<number>(0)
  const [drillSource, setDrillSource] = useState<'live_api' | 'gold_snapshot'>('gold_snapshot')

  useEffect(() => {
    let active = true
    fetchSupplyProjectsDrilldown({
      provinceCode: selectedProvCode,
      tipeRumah: tipeFilter,
      goldOnline,
      bundle,
    }).then((res) => {
      if (!active) return
      setProjects(res.rows)
      setTotalMatched(res.totalMatched)
      setDrillSource(res.source)
    })
    return () => {
      active = false
    }
  }, [selectedProvCode, tipeFilter, goldOnline, bundle])

  const top15Prov = by_province.slice(0, 15)
  const visibleProjects = freshOnly ? projects.filter((p) => !p.is_stale) : projects

  return (
    <div className="space-y-6">
      {/* Mandatory Non-Stock Warning Banner */}
      <div className="bg-rose-50 border border-rose-200 rounded-2xl p-4 flex items-start gap-3 text-xs text-rose-900">
        <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
        <div>
          <span className="font-bold">Batas Semantik BP Tapera (`is_stock_snapshot = false`):</span>{' '}
          Seluruh angka pada halaman ini merepresentasikan{' '}
          <strong>jumlah proyek dengan status terakhir tercatat</strong> (rentang{' '}
          <code>state_as_of</code>: {summary.state_as_of_min} s.d. {summary.state_as_of_max}),{' '}
          <strong>BUKAN stok rumah tersedia / unit belum terjual</strong>. Agregasi provinsi
          menggunakan pemetaan resmi <code>regency_code → dim_geo.province_code</code> (mencakup
          penuh 38/38 provinsi termasuk Kep. Riau = 461 proyek; 10 proyek tanpa{' '}
          <code>regency_code</code> dikecualikan dari agregasi kabupaten).
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          title="Proyek Tercatat (Tapera)"
          value={fmtInt(summary.total_projects_recorded)}
          subtitle={`Cakupan ${summary.provinces_covered} provinsi · ${summary.regencies_covered}/514 kab/kota berkode`}
          badge={`${summary.regency_code_null_rows} baris regency_code NULL`}
          badgeTone="slate"
          icon={<Building2 className="w-4 h-4 text-indigo-600" />}
          note="Bukan stok"
        />
        <KpiCard
          title="Proyek Segar (≤ 12 Bulan)"
          value={fmtInt(summary.fresh_projects)}
          subtitle={`${fmtPct(summary.fresh_share_pct, 1)} dari total proyek (is_stale=False)`}
          badge={`${fmtInt(summary.stale_projects)} proyek stale (>12 bln)`}
          badgeTone="amber"
          icon={<Clock className="w-4 h-4 text-amber-600" />}
        />
        <KpiCard
          title="Pengembang Unik Tercatat"
          value={fmtInt(summary.unique_developers)}
          subtitle="Tersebar di seluruh asosiasi pengembang"
          badge="Top: Perumnas (112 proyek)"
          badgeTone="indigo"
          icon={<Users className="w-4 h-4 text-indigo-600" />}
        />
        <KpiCard
          title="Dominasi Rumah Tapak"
          value={fmtPct(summary.tapak_share_pct, 2)}
          subtitle={`Tapak: ${fmtInt(summary.tapak_projects)} · Susun: ${fmtInt(summary.susun_projects)}`}
          badge="Rentang 2020-06 s.d. 2026-11"
          badgeTone="emerald"
          icon={<CheckCircle2 className="w-4 h-4 text-emerald-600" />}
        />
      </div>

      {/* Top 15 Provinces Stacked Fresh vs Stale */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="mb-4">
          <h2 className="text-base font-bold text-slate-900">
            Top 15 Provinsi — Proyek dengan Status Terakhir Tercatat (Segar vs Stale)
          </h2>
          <p className="text-xs text-slate-500">
            Klik batang provinsi untuk memfilter tabel drilldown proyek di bawah · Tanggal{' '}
            <code>state_as_of</code> berbeda antar wilayah (terbaru 2026-11)
          </p>
        </div>

        <div className="h-[390px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={top15Prov}
              layout="vertical"
              margin={{ top: 0, right: 20, left: 10, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
              <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} />
              <YAxis
                type="category"
                dataKey="province_name"
                width={145}
                tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
                tickLine={false}
              />
              <Tooltip
                formatter={(v: number, name: string) => [
                  `${fmtInt(v)} proyek`,
                  name === 'fresh_projects' ? 'Segar (≤12 bln)' : 'Stale (>12 bln)',
                ]}
                contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
              />
              <Legend
                formatter={(val) =>
                  val === 'fresh_projects' ? 'Proyek Segar (≤12 bln)' : 'Proyek Stale (>12 bln)'
                }
                wrapperStyle={{ fontSize: '12px' }}
              />
              <Bar
                dataKey="fresh_projects"
                stackId="a"
                fill="#059669"
                barSize={16}
                onClick={(d) => d?.province_code && setSelectedProvCode(d.province_code)}
                className="cursor-pointer"
              />
              <Bar
                dataKey="stale_projects"
                stackId="a"
                fill="#cbd5e1"
                radius={[0, 5, 5, 0]}
                barSize={16}
                onClick={(d) => d?.province_code && setSelectedProvCode(d.province_code)}
                className="cursor-pointer"
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* State Year Distribution + Top Associations / Developers */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">
            Distribusi Tahun Status Terakhir Tercatat (`state_year`)
          </h3>
          <p className="text-xs text-slate-500 mb-4">
            Menunjukkan kapan pembaruan terakhir tiap proyek tercatat (bukan tren pertumbuhan stok)
          </p>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={by_state_year} margin={{ top: 5, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                <XAxis dataKey="state_year" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} />
                <Tooltip
                  formatter={(v: number) => [`${fmtInt(v)} proyek`, 'Status Tercatat']}
                  contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
                />
                <Bar dataKey="projects" fill="#4f46e5" radius={[6, 6, 0, 0]} barSize={32} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <h3 className="text-sm font-bold text-slate-900 mb-1">
            Distribusi Asosiasi Pengembang &amp; Top Pengembang
          </h3>
          <p className="text-xs text-slate-500 mb-3">
            475 proyek tidak mencantumkan asosiasi (NULL = normal)
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <div className="text-[11px] font-bold uppercase text-slate-500 mb-2">
                Top Asosiasi
              </div>
              <div className="space-y-2">
                {by_asosiasi.slice(0, 7).map((a) => {
                  const pct = (a.projects / summary.total_projects_recorded) * 100
                  return (
                    <div key={a.asosiasi} className="text-xs">
                      <div className="flex justify-between mb-0.5">
                        <span className="font-medium text-slate-700 truncate pr-2">
                          {a.asosiasi}
                        </span>
                        <span className="tabular-nums text-slate-500">{fmtInt(a.projects)}</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full bg-indigo-500 rounded-full"
                          style={{ width: `${Math.max(3, pct)}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
            <div>
              <div className="text-[11px] font-bold uppercase text-slate-500 mb-2">
                Top 7 Pengembang
              </div>
              <div className="space-y-1.5">
                {top15_developers.slice(0, 7).map((d, idx) => (
                  <div
                    key={d.pengembang}
                    className="flex items-center justify-between gap-2 text-xs py-1 border-b border-slate-100 last:border-0"
                  >
                    <span className="truncate text-slate-700">
                      <span className="text-slate-400 mr-1">{idx + 1}.</span>
                      {d.pengembang}
                    </span>
                    <span className="tabular-nums font-semibold text-slate-900 shrink-0">
                      {d.projects}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Live Project Drilldown Table */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Drilldown Proyek Tercatat per Provinsi
            </h2>
            <p className="text-xs text-slate-500">
              Sumber:{' '}
              <strong>
                {drillSource === 'live_api'
                  ? 'Live Gold API (/supply)'
                  : 'Sample Snapshot (jalankan gold_api.py untuk query live penuh)'}
              </strong>{' '}
              · Menampilkan {visibleProjects.length} dari {fmtInt(totalMatched)} proyek cocok
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              value={selectedProvCode}
              onChange={(e) => setSelectedProvCode(e.target.value)}
              className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5 font-medium text-slate-700"
              aria-label="Filter provinsi proyek Tapera"
            >
              {by_province.map((p) => (
                <option key={p.province_code} value={p.province_code}>
                  {p.province_name} ({fmtInt(p.projects)})
                </option>
              ))}
            </select>
            <select
              value={tipeFilter}
              onChange={(e) => setTipeFilter(e.target.value)}
              className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 font-medium text-slate-700"
              aria-label="Filter tipe rumah"
            >
              <option value="ALL">Semua Tipe</option>
              <option value="tapak">Tapak</option>
              <option value="susun">Susun</option>
            </select>
            <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 bg-slate-50 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={freshOnly}
                onChange={(e) => setFreshOnly(e.target.checked)}
                className="rounded text-indigo-600"
              />
              <span className="font-medium text-slate-700">Hanya Segar (≤12 bln)</span>
            </label>
          </div>
        </div>

        <div className="overflow-x-auto max-h-[340px] border border-slate-200 rounded-xl">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 sticky top-0 border-b border-slate-200">
              <tr>
                <th className="px-3 py-2 font-semibold">Perumahan</th>
                <th className="px-3 py-2 font-semibold">Pengembang</th>
                <th className="px-3 py-2 font-semibold">Kabupaten / Kota</th>
                <th className="px-3 py-2 font-semibold">Tipe</th>
                <th className="px-3 py-2 font-semibold">Status Per (`state_as_of`)</th>
                <th className="px-3 py-2 font-semibold">Kesegaran</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {visibleProjects.map((p, idx) => (
                <tr key={`${p.perumahan}-${p.pengembang}-${idx}`} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-medium text-slate-900">{p.perumahan}</td>
                  <td className="px-3 py-2 text-slate-700">{p.pengembang}</td>
                  <td className="px-3 py-2 text-slate-600">{p.kabupaten}</td>
                  <td className="px-3 py-2 capitalize text-slate-700">{p.tipe_rumah}</td>
                  <td className="px-3 py-2 font-mono text-slate-700">{p.state_as_of}</td>
                  <td className="px-3 py-2">
                    <span
                      className={`inline-flex px-2 py-0.5 rounded-full text-[11px] font-medium ${
                        p.is_stale
                          ? 'bg-slate-100 text-slate-600'
                          : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      }`}
                    >
                      {p.is_stale ? `Stale (${p.age_months} bln)` : `Segar (${p.age_months} bln)`}
                    </span>
                  </td>
                </tr>
              ))}
              {visibleProjects.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                    Tidak ada proyek yang cocok pada sampel saat ini. Jalankan{' '}
                    <code>scripts/gold_api.py --serve --port 8080</code> untuk drilldown penuh.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
