import { useDeferredValue, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Search, ShieldAlert } from 'lucide-react'
import type { DashboardBundle } from '../types/housing'
import {
  fmtDari100,
  fmtKeluarga,
  fmtNum,
  fmtPct,
  PUBLIC_QUADRANT_META,
  titleCaseRegion,
} from '../utils/format'

interface Props {
  bundle: DashboardBundle
}

type IssueType = 'b1' | 'b2'
type UnitType = 'pct' | 'hh'

function safePct(v: number | null | undefined, digits = 1): string {
  if (v === null || v === undefined || Number.isNaN(v)) return '—'
  return fmtPct(v, digits)
}

export function RegionConditionPage({ bundle }: Props) {
  const [issueType, setIssueType] = useState<IssueType>('b2')
  const [unitType, setUnitType] = useState<UnitType>('pct')
  const [selectedQuad, setSelectedQuad] = useState<string>('ALL')
  const [regencyQuery, setRegencyQuery] = useState<string>('')
  const [visibleProvCount, setVisibleProvCount] = useState<number>(12)

  const deferredQuery = useDeferredValue(regencyQuery)
  const provTable = bundle.indicators.policy_quadrants_38_provinces.province_policy_table

  /* ---------- Chart Data ---------- */
  const topProvinces = useMemo(() => {
    const mapped = provTable.map((p) => {
      const val =
        issueType === 'b1'
          ? unitType === 'pct'
            ? p.b1_pct_2026
            : p.b1_hh_k_2026
          : unitType === 'pct'
            ? p.b2_pct_2026
            : p.b2_hh_k_2026
      return {
        code: p.geography_code,
        name: titleCaseRegion(p.geography_name),
        val,
        pct: issueType === 'b1' ? p.b1_pct_2026 : p.b2_pct_2026,
        hh_k: issueType === 'b1' ? p.b1_hh_k_2026 : p.b2_hh_k_2026,
        quad: p.policy_quadrant,
      }
    })
    return mapped.sort((a, b) => b.val - a.val).slice(0, 12)
  }, [provTable, issueType, unitType])

  const xDomain = useMemo<[number, number]>(() => {
    const max = topProvinces[0]?.val ?? 0
    return [0, Math.ceil(max * 1.1)]
  }, [topProvinces])

  /* ---------- Dynamic Insight ---------- */
  const dynamicInsight = useMemo(() => {
    const top1 = topProvinces[0]
    if (!top1) return ''
    if (issueType === 'b2' && unitType === 'pct') {
      return `${top1.name} tertinggi secara persentase (${fmtPct(top1.pct, 1)} — ${fmtDari100(top1.pct)} tinggal di rumah belum layak). Bandingkan dengan mode "Jumlah Keluarga" untuk melihat pergeseran ke provinsi berpopulasi besar.`
    }
    if (issueType === 'b2' && unitType === 'hh') {
      return `${top1.name} terbanyak secara jumlah keluarga (${fmtKeluarga(top1.hh_k)}). Persentase dan jumlah sama-sama penting untuk melihat beban relatif vs absolut.`
    }
    if (issueType === 'b1' && unitType === 'pct') {
      return `${top1.name} proporsi tertinggi warga belum punya rumah (${fmtPct(top1.pct, 1)} — ${fmtDari100(top1.pct)}), khas kota besar dengan harga rumah tinggi.`
    }
    return `${top1.name} mencatat jumlah keluarga belum punya rumah tertinggi (${fmtKeluarga(top1.hh_k)}).`
  }, [topProvinces, issueType, unitType])

  /* ---------- Quadrant Filtering & Limit ---------- */
  const filteredProvinces = useMemo(() => {
    const arr =
      selectedQuad === 'ALL'
        ? provTable
        : provTable.filter((p) => p.policy_quadrant === selectedQuad)
    return [...arr].sort((a, b) => b.b2_pct_2026 - a.b2_pct_2026)
  }, [provTable, selectedQuad])

  const visibleProvinces = useMemo(
    () => filteredProvinces.slice(0, visibleProvCount),
    [filteredProvinces, visibleProvCount],
  )

  const quadCounts = useMemo(() => {
    const counts: Record<string, number> = {}
    for (const p of provTable) {
      counts[p.policy_quadrant] = (counts[p.policy_quadrant] ?? 0) + 1
    }
    return counts
  }, [provTable])

  /* ---------- 514 Kab/Kota Combined ---------- */
  const regencyCombined = useMemo(() => {
    const map = new Map<
      string,
      {
        code: string
        name: string
        b1_pct: number | null
        b2_pct: number | null
        b2_hh_k: number | null
        layak_pct: number | null
      }
    >()

    for (const r of bundle.fallback.backlog_regency_2026) {
      const key = r.geography_code || r.geography_name
      const entry = map.get(key) ?? {
        code: r.geography_code || '—',
        name: titleCaseRegion(r.geography_name),
        b1_pct: null,
        b2_pct: null,
        b2_hh_k: null,
        layak_pct: null,
      }
      if (r.backlog_type === 'backlog_1') {
        entry.b1_pct = r.backlog_pct
      } else {
        entry.b2_pct = r.backlog_pct
        entry.b2_hh_k = r.backlog_households_thousand
      }
      map.set(key, entry)
    }

    for (const c of bundle.fallback.condition_regency) {
      if (c.indicator_code !== 'hunian_layak_pct') continue
      const key = c.geography_code || c.geography_name
      const entry = map.get(key)
      if (entry) entry.layak_pct = c.value
    }

    return [...map.values()].sort((a, b) => a.name.localeCompare(b.name))
  }, [bundle])

  const matchedRegencies = useMemo(() => {
    const q = deferredQuery.trim().toLowerCase()
    if (!q) return regencyCombined.slice(0, 12)
    return regencyCombined
      .filter((r) => r.name.toLowerCase().includes(q) || r.code.includes(q))
      .slice(0, 24)
  }, [regencyCombined, deferredQuery])

  const barXFormatter = (v: number) => {
    if (unitType === 'pct') return `${v}%`
    return v >= 1000 ? `${(v / 1000).toFixed(1)} jt` : `${v} rb`
  }

  return (
    <div className="space-y-8 max-w-6xl mx-auto px-4 sm:px-6 py-6">
      
      {/* 1. HEADER */}
      <section className="border-b border-slate-200 pb-6">
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-slate-900 leading-tight">
          Kondisi Kebutuhan Rumah di 38 Provinsi
        </h1>
        <p className="mt-2 text-base text-slate-600">
          Masalah perumahan terbagi menjadi dua hal berbeda yang sengaja tidak dijumlahkan:
        </p>
      </section>

      {/* 2. PENJELASAN 2 MASALAH (Card Sejajar) */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl bg-blue-50 p-6 border border-blue-100">
          <h2 className="text-lg font-bold text-blue-800 mb-2">1. Belum Punya Rumah Sendiri (Backlog 1)</h2>
          <p className="text-sm text-slate-700 leading-relaxed">
            Keluarga yang <strong>mengontrak, menyewa, atau menumpang</strong>. Tinggi di kota besar karena harga rumah mahal.
          </p>
        </div>
        <div className="rounded-xl bg-sky-50 p-6 border border-sky-100">
          <h2 className="text-lg font-bold text-sky-800 mb-2">2. Rumah Belum Layak Huni (Backlog 2)</h2>
          <p className="text-sm text-slate-700 leading-relaxed">
            Kondisi fisik (atap, dinding, lantai, luas, sanitasi) <strong>belum memenuhi standar layak</strong>.
          </p>
        </div>
      </section>

      {/* 3. GRAFIK RANKING (Satu Card Lebar) */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">12 Provinsi Teratas (2026)</h2>
            <p className="mt-1 text-sm text-slate-500">Pilih kategori dan satuan yang ingin dilihat.</p>
          </div>
          
          <div className="flex flex-wrap gap-2">
            {/* Toggle Isu */}
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
              <button
                aria-pressed={issueType === 'b1'}
                onClick={() => setIssueType('b1')}
                className={`rounded-md px-3 py-1.5 text-sm font-semibold transition ${issueType === 'b1' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-900'}`}
              >
                Belum Punya
              </button>
              <button
                aria-pressed={issueType === 'b2'}
                onClick={() => setIssueType('b2')}
                className={`rounded-md px-3 py-1.5 text-sm font-semibold transition ${issueType === 'b2' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-900'}`}
              >
                Belum Layak
              </button>
            </div>
            
            {/* Toggle Satuan */}
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
              <button
                aria-pressed={unitType === 'pct'}
                onClick={() => setUnitType('pct')}
                className={`rounded-md px-3 py-1.5 text-sm font-semibold transition ${unitType === 'pct' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-900'}`}
              >
                Persentase
              </button>
              <button
                aria-pressed={unitType === 'hh'}
                onClick={() => setUnitType('hh')}
                className={`rounded-md px-3 py-1.5 text-sm font-semibold transition ${unitType === 'hh' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-900'}`}
              >
                Jumlah KK
              </button>
            </div>
          </div>
        </div>

        <div className="bg-blue-50/50 rounded-lg p-4 mb-6 border border-blue-100">
          <p className="text-sm text-slate-800 leading-relaxed"><strong className="text-blue-800">Sorotan: </strong>{dynamicInsight}</p>
        </div>

        <div className="h-[400px] w-full" role="img" aria-label="Grafik peringkat provinsi">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={topProvinces} layout="vertical" margin={{ top: 0, right: 30, left: 10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E2E8F0" />
              <XAxis type="number" domain={xDomain} tick={{ fontSize: 12, fill: '#64748B' }} tickFormatter={barXFormatter} tickLine={false} axisLine={false} />
              <YAxis type="category" dataKey="name" width={150} tick={{ fontSize: 13, fill: '#1E293B', fontWeight: 600 }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ borderRadius: '8px', border: '1px solid #CBD5E1' }} formatter={(_v, _n, item) => {
                const p = item?.payload as any
                if (!p) return ['—', '']
                return [`${fmtPct(p.pct, 1)} (${fmtKeluarga(p.hh_k)})`, issueType === 'b1' ? 'Belum Punya' : 'Belum Layak']
              }} />
              <Bar dataKey="val" radius={[0, 4, 4, 0]}>
                {topProvinces.map((entry) => (
                  <Cell key={entry.code} fill={issueType === 'b1' ? '#2563EB' : '#0EA5E9'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* 4. KELOMPOK PRIORITAS & DAFTAR PROVINSI (Dibatasi) */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Peta 4 Kelompok Prioritas</h2>
            <p className="mt-1 text-sm text-slate-500">Saring provinsi berdasarkan fokus perbaikan.</p>
          </div>
          {selectedQuad !== 'ALL' && (
            <button onClick={() => setSelectedQuad('ALL')} className="text-sm font-semibold text-blue-600 hover:underline">
              Tampilkan Semua
            </button>
          )}
        </div>

        {/* Tombol Filter Kelompok */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
          {Object.entries(PUBLIC_QUADRANT_META).map(([key, meta]) => {
            const active = selectedQuad === key
            return (
              <button
                key={key}
                onClick={() => setSelectedQuad(active ? 'ALL' : key)}
                className={`text-left rounded-lg p-3 transition border ${active ? 'bg-blue-50 border-blue-500' : 'bg-slate-50 border-slate-200 hover:border-blue-300'}`}
              >
                <div className="flex justify-between items-center mb-1">
                  <span className="text-xs font-bold text-slate-800">{meta.title}</span>
                  <span className="text-xs font-bold text-blue-700 bg-white px-1.5 py-0.5 rounded border border-blue-100">{quadCounts[key] ?? 0}</span>
                </div>
                <div className="text-[11px] text-slate-500 line-clamp-2">{meta.shortTitle}</div>
              </button>
            )
          })}
        </div>

        {/* Grid Provinsi (Limit 12) */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-4">
          {visibleProvinces.map((p) => {
            const qm = PUBLIC_QUADRANT_META[p.policy_quadrant] ?? PUBLIC_QUADRANT_META.Q4_Relatif_Terkendali
            return (
              <div key={p.geography_code} className="rounded-lg bg-slate-50 p-4 border border-slate-200">
                <div className="flex items-center justify-between mb-3 border-b border-slate-200 pb-2">
                  <div className="font-bold text-sm text-slate-900">{titleCaseRegion(p.geography_name)}</div>
                  <span className="text-[10px] font-bold text-slate-500 uppercase tracking-wide">{qm.shortTitle}</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <div>
                    <div className="text-xs text-slate-500 mb-0.5">Belum Punya</div>
                    <div className="font-bold text-blue-700">{safePct(p.b1_pct_2026)}</div>
                    <div className="text-xs text-slate-600">{fmtKeluarga(p.b1_hh_k_2026)}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-500 mb-0.5">Belum Layak</div>
                    <div className="font-bold text-sky-700">{safePct(p.b2_pct_2026)}</div>
                    <div className="text-xs text-slate-600">{fmtKeluarga(p.b2_hh_k_2026)}</div>
                  </div>
                </div>
              </div>
            )
          })}
        </div>

        {/* Tombol Load More Provinsi */}
        {visibleProvCount < filteredProvinces.length && (
          <div className="text-center pt-2">
            <button
              onClick={() => setVisibleProvCount((v) => v + 12)}
              className="rounded-lg border border-slate-300 bg-white px-6 py-2.5 text-sm font-semibold text-slate-700 hover:border-blue-500 hover:text-blue-700 transition"
            >
              Tampilkan Lebih Banyak ({filteredProvinces.length - visibleProvCount} tersisa)
            </button>
          </div>
        )}
      </section>

      {/* 5. PENCARIAN KABUPATEN/KOTA (Tabel Bersih) */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Cari Kabupaten / Kota (514 Daerah)</h2>
            <p className="mt-1 text-sm text-slate-500">Ketik nama daerah untuk melihat detailnya.</p>
          </div>
          <div className="relative w-full md:w-80">
            <label htmlFor="regency-search" className="sr-only">Cari daerah</label>
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400" />
            <input
              id="regency-search"
              type="text"
              value={regencyQuery}
              onChange={(e) => setRegencyQuery(e.target.value)}
              placeholder="Contoh: Surakarta, Sleman..."
              className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2.5 pl-11 pr-4 text-sm text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none transition-all"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-3 font-semibold">Kabupaten / Kota</th>
                <th className="py-3 text-right font-semibold">Belum Punya (%)</th>
                <th className="py-3 text-right font-semibold">Belum Layak (%)</th>
                <th className="py-3 text-right font-semibold">Jumlah Belum Layak</th>
                <th className="py-3 text-right font-semibold">Layak Huni (2025)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {matchedRegencies.map((r) => (
                <tr key={`${r.code}-${r.name}`} className="hover:bg-slate-50 transition-colors">
                  <td className="py-3.5 font-medium text-slate-900">{r.name}</td>
                  <td className="py-3.5 text-right font-semibold text-blue-700">
                    {r.b1_pct !== null ? fmtPct(r.b1_pct, 1) : <span className="text-slate-400" title="Data tidak tersedia"><ShieldAlert className="h-4 w-4 inline" /></span>}
                  </td>
                  <td className="py-3.5 text-right font-semibold text-sky-700">{safePct(r.b2_pct)}</td>
                  <td className="py-3.5 text-right text-slate-600">{r.b2_hh_k !== null ? `${fmtNum(r.b2_hh_k, 1)} ribu KK` : '—'}</td>
                  <td className="py-3.5 text-right font-semibold text-emerald-700">{safePct(r.layak_pct)}</td>
                </tr>
              ))}
              {matchedRegencies.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-slate-500">Daerah tidak ditemukan. Coba kata kunci lain.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

    </div>
  )
}