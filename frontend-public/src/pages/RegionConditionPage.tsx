import { useMemo, useState } from 'react'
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
import { Home, Search, ShieldAlert, Wrench } from 'lucide-react'
import type { DashboardBundle } from '../types/housing'
import {
  fmtDari100,
  fmtKeluarga,
  fmtNum,
  fmtPct,
  PUBLIC_QUADRANT_META,
  titleCaseRegion,
} from '../utils/format'
import { HowToReadBox } from '../components/HowToReadBox'

interface Props {
  bundle: DashboardBundle
}

export function RegionConditionPage({ bundle }: Props) {
  const [issueType, setIssueType] = useState<'b1' | 'b2'>('b2')
  const [unitType, setUnitType] = useState<'pct' | 'hh'>('pct')
  const [selectedQuad, setSelectedQuad] = useState<string>('ALL')
  const [regencyQuery, setRegencyQuery] = useState<string>('')

  const provTable = bundle.indicators.policy_quadrants_38_provinces.province_policy_table

  // Top 12 provinces for the selected issue & unit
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

  // Dynamic plain-language insight for the active toggle
  const dynamicInsight = useMemo(() => {
    const top1 = topProvinces[0]
    if (!top1) return ''
    if (issueType === 'b2' && unitType === 'pct') {
      return `Secara persentase, ${top1.name} paling tinggi (${fmtPct(top1.pct, 1)} — artinya ${fmtDari100(top1.pct)} tinggal di rumah belum layak). Coba klik tombol "Jumlah Keluarga" untuk melihat bagaimana urutannya langsung berubah ke Jawa!`
    }
    if (issueType === 'b2' && unitType === 'hh') {
      return `Secara jumlah keluarga, ${top1.name} terbanyak se-Indonesia (${fmtKeluarga(top1.hh_k)}) karena jumlah penduduknya sangat besar. Inilah mengapa melihat Persentase DAN Jumlah Keluarga sama-sama penting.`
    }
    if (issueType === 'b1' && unitType === 'pct') {
      return `Secara persentase, ${top1.name} memiliki proporsi warga belum punya rumah tertinggi (${fmtPct(top1.pct, 1)} — ${fmtDari100(top1.pct)}), khas kota besar dengan harga rumah tinggi dan banyak perantau.`
    }
    return `Secara jumlah keluarga, ${top1.name} mencatat angka tertinggi (${fmtKeluarga(top1.hh_k)}) yang belum memiliki rumah sendiri.`
  }, [topProvinces, issueType, unitType])

  // Quadrant filtered province cards
  const filteredProvinces = useMemo(() => {
    const arr =
      selectedQuad === 'ALL'
        ? provTable
        : provTable.filter((p) => p.policy_quadrant === selectedQuad)
    return [...arr].sort((a, b) => b.b2_pct_2026 - a.b2_pct_2026)
  }, [provTable, selectedQuad])

  const quadCounts = useMemo(() => {
    const counts: Record<string, number> = {}
    for (const p of provTable) {
      counts[p.policy_quadrant] = (counts[p.policy_quadrant] ?? 0) + 1
    }
    return counts
  }, [provTable])

  // 514 Kabupaten/Kota search combining backlog_1, backlog_2, and hunian layak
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
      if (entry) {
        entry.layak_pct = c.value
      }
    }

    return [...map.values()].sort((a, b) => a.name.localeCompare(b.name))
  }, [bundle])

  const matchedRegencies = useMemo(() => {
    const q = regencyQuery.trim().toLowerCase()
    if (!q) return regencyCombined.slice(0, 12)
    return regencyCombined
      .filter((r) => r.name.toLowerCase().includes(q) || r.code.includes(q))
      .slice(0, 24)
  }, [regencyCombined, regencyQuery])

  return (
    <div className="space-y-6">
      {/* 2 Problems Explainer */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="text-xl font-extrabold text-slate-900">
          Kondisi Kebutuhan Rumah di 38 Provinsi & 514 Kabupaten/Kota
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Di Indonesia, masalah perumahan terbagi menjadi <strong>2 hal berbeda</strong> yang
          sengaja <strong>tidak dijumlahkan</strong>:
        </p>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="rounded-2xl border border-blue-200 bg-blue-50/60 p-4 flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-900 text-white">
              <Home className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-sm font-extrabold text-blue-950">
                1. Belum Punya Rumah Sendiri (Backlog 1)
              </h2>
              <p className="mt-1 text-xs text-slate-700 leading-relaxed">
                Keluarga yang masih <strong>mengontrak, menyewa, atau menumpang</strong>. Biasanya
                tinggi di kota besar dan provinsi berpenghasilan tinggi karena harga rumah mahal.
              </p>
            </div>
          </div>

          <div className="rounded-2xl border border-amber-200 bg-amber-50/60 p-4 flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-600 text-white">
              <Wrench className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-sm font-extrabold text-amber-950">
                2. Rumah Belum Layak Huni (Backlog 2)
              </h2>
              <p className="mt-1 text-xs text-slate-700 leading-relaxed">
                Keluarga yang kondisi fisik rumahnya (atap, dinding, lantai, luas, air minum, atau
                sanitasi) <strong>belum memenuhi standar layak</strong>. Biasanya tinggi di daerah
                yang butuh bantuan perbaikan fisik rumah.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Ranking Chart with Plain-Language Toggles */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 className="text-base font-extrabold text-slate-900">
              12 Provinsi Teratas —{' '}
              {issueType === 'b1' ? 'Belum Punya Rumah Sendiri' : 'Rumah Belum Layak Huni'} (2026)
            </h2>
            <p className="text-xs text-slate-500">
              Bandingkan sudut pandang <strong>Persentase (%)</strong> vs{' '}
              <strong>Jumlah Keluarga</strong>
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {/* Issue Toggle */}
            <div className="inline-flex rounded-xl bg-slate-100 p-1">
              <button
                onClick={() => setIssueType('b1')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  issueType === 'b1'
                    ? 'bg-blue-900 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Belum Punya Rumah
              </button>
              <button
                onClick={() => setIssueType('b2')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  issueType === 'b2'
                    ? 'bg-amber-600 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Rumah Belum Layak
              </button>
            </div>

            {/* Unit Toggle */}
            <div className="inline-flex rounded-xl bg-slate-100 p-1">
              <button
                onClick={() => setUnitType('pct')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  unitType === 'pct'
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Persentase (%) — Seberapa Parah
              </button>
              <button
                onClick={() => setUnitType('hh')}
                className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                  unitType === 'hh'
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Jumlah Keluarga — Seberapa Banyak
              </button>
            </div>
          </div>
        </div>

        {/* Dynamic Insight Strip */}
        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-700 leading-relaxed">
          <strong className="text-blue-950">Sorotan: </strong>
          {dynamicInsight}
        </div>

        <div className="mt-5 h-[390px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={topProvinces}
              layout="vertical"
              margin={{ top: 4, right: 32, left: 10, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
              <XAxis
                type="number"
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickFormatter={(v) =>
                  unitType === 'pct' ? `${v}%` : v >= 1000 ? `${(v / 1000).toFixed(1)} jt` : `${v} rb`
                }
              />
              <YAxis
                type="category"
                dataKey="name"
                width={155}
                tick={{ fontSize: 11.5, fill: '#334155', fontWeight: 600 }}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: '12px',
                  border: '1px solid #cbd5e1',
                  fontSize: '12px',
                }}
                formatter={(_value: number, _name: string, props: { payload?: { pct: number; hh_k: number } }) => {
                  const p = props.payload
                  if (!p) return ['—', '']
                  return [
                    `${fmtPct(p.pct, 1)} (${fmtKeluarga(p.hh_k)})`,
                    issueType === 'b1' ? 'Belum Punya Rumah' : 'Rumah Belum Layak',
                  ]
                }}
              />
              <Bar dataKey="val" radius={[0, 6, 6, 0]}>
                {topProvinces.map((entry, idx) => (
                  <Cell
                    key={entry.code}
                    fill={
                      issueType === 'b1'
                        ? idx < 3
                          ? '#1e3a8a'
                          : '#60a5fa'
                        : idx < 3
                          ? '#d97706'
                          : '#fbbf24'
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Mode <strong>Persentase (%)</strong> menunjukkan daerah mana yang paling berat bebannya per
          100 keluarga. Mode <strong>Jumlah Keluarga</strong> menunjukkan daerah mana yang paling
          banyak penduduk terdampaknya sehingga membutuhkan anggaran paling besar.
        </HowToReadBox>
      </section>

      {/* 4 Province Groups in Plain Indonesian */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-extrabold text-slate-900">
              Peta 4 Kelompok Prioritas 38 Provinsi
            </h2>
            <p className="text-xs text-slate-600">
              Klik salah satu kelompok di bawah untuk menyaring daftar provinsi.
            </p>
          </div>
          {selectedQuad !== 'ALL' && (
            <button
              onClick={() => setSelectedQuad('ALL')}
              className="text-xs font-bold text-blue-800 hover:underline self-start"
            >
              Tampilkan Semua 38 Provinsi
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {Object.entries(PUBLIC_QUADRANT_META).map(([key, meta]) => {
            const active = selectedQuad === key
            return (
              <button
                key={key}
                onClick={() => setSelectedQuad(active ? 'ALL' : key)}
                className={`text-left rounded-2xl border p-4 transition ${
                  active
                    ? 'ring-2 ring-blue-900 border-blue-900 bg-white shadow-sm'
                    : `${meta.cardClass} hover:shadow-xs`
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold text-slate-900">{meta.title}</span>
                  <span className="rounded-full bg-white px-2 py-0.5 text-xs font-bold text-slate-700 border border-slate-200">
                    {quadCounts[key] ?? 0} Prov.
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-700 leading-relaxed">{meta.summary}</p>
              </button>
            )
          })}
        </div>

        {/* Clean Province Cards Grid */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 pt-2">
          {filteredProvinces.map((p) => {
            const qm = PUBLIC_QUADRANT_META[p.policy_quadrant] ?? PUBLIC_QUADRANT_META.Q4_Relatif_Terkendali
            return (
              <div
                key={p.geography_code}
                className="rounded-xl border border-slate-200 bg-slate-50/60 p-3.5 hover:bg-white transition"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="font-bold text-sm text-slate-900">
                    {titleCaseRegion(p.geography_name)}
                  </div>
                  <span
                    className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold ${qm.badgeClass}`}
                  >
                    {qm.shortTitle}
                  </span>
                </div>
                <div className="mt-2.5 grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-white p-2 border border-slate-200/70">
                    <div className="text-[10px] text-slate-500">Belum Punya Rumah</div>
                    <div className="font-extrabold text-blue-950">{fmtPct(p.b1_pct_2026, 1)}</div>
                    <div className="text-[10px] text-slate-500">{fmtKeluarga(p.b1_hh_k_2026)}</div>
                  </div>
                  <div className="rounded-lg bg-white p-2 border border-slate-200/70">
                    <div className="text-[10px] text-slate-500">Rumah Belum Layak</div>
                    <div className="font-extrabold text-amber-700">{fmtPct(p.b2_pct_2026, 1)}</div>
                    <div className="text-[10px] text-slate-500">{fmtKeluarga(p.b2_hh_k_2026)}</div>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* Search 514 Kabupaten/Kota */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-extrabold text-slate-900">
              Cari Kabupaten atau Kota Kamu (514 Daerah)
            </h2>
            <p className="text-xs text-slate-600">
              Ketik nama kota/kabupaten (contoh: <em>Surakarta, Sleman, Bandung, Malang, Jayawijaya</em>)
            </p>
          </div>
          <div className="relative sm:w-80">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={regencyQuery}
              onChange={(e) => setRegencyQuery(e.target.value)}
              placeholder="Ketik nama kabupaten / kota..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2.5 pl-10 pr-4 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs text-slate-500">
                <th className="py-2.5 pr-4 font-bold">Kabupaten / Kota</th>
                <th className="py-2.5 px-3 font-bold text-right">Belum Punya Rumah (%)</th>
                <th className="py-2.5 px-3 font-bold text-right">Rumah Belum Layak (%)</th>
                <th className="py-2.5 px-3 font-bold text-right">Jumlah Rumah Belum Layak</th>
                <th className="py-2.5 pl-3 font-bold text-right">Rumah Layak Huni (2025)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {matchedRegencies.map((r) => (
                <tr key={`${r.code}-${r.name}`} className="hover:bg-slate-50">
                  <td className="py-3 pr-4 font-semibold text-slate-900">{r.name}</td>
                  <td className="py-3 px-3 text-right font-semibold text-blue-900">
                    {r.b1_pct !== null ? (
                      fmtPct(r.b1_pct, 1)
                    ) : (
                      <span
                        className="inline-flex items-center gap-1 text-xs font-normal text-slate-400"
                        title="Data tidak tersedia di sumber resmi BPS (bukan 0%)"
                      >
                        <ShieldAlert className="h-3.5 w-3.5" /> Tidak tersedia
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-3 text-right font-semibold text-amber-700">
                    {fmtPct(r.b2_pct, 1)}
                  </td>
                  <td className="py-3 px-3 text-right text-slate-600 text-xs">
                    {r.b2_hh_k !== null ? `${fmtNum(r.b2_hh_k, 1)} ribu KK` : '—'}
                  </td>
                  <td className="py-3 pl-3 text-right font-semibold text-emerald-700">
                    {fmtPct(r.layak_pct, 1)}
                  </td>
                </tr>
              ))}
              {matchedRegencies.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-sm text-slate-500">
                    Daerah &ldquo;{regencyQuery}&rdquo; tidak ditemukan. Coba ketik kata kunci lebih singkat.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
