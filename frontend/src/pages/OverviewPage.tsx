import { useEffect, useState } from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  TrendingUp,
  Home,
  AlertTriangle,
  Building2,
  ArrowRight,
  Info,
} from 'lucide-react'
import type { BuildingType, DashboardBundle, PriceIndexRow, TabId, Vintage } from '../types/housing'
import { fetchPriceIndexSeries } from '../services/api'
import { fmtHouseholds, fmtInt, fmtNum, fmtPct } from '../utils/format'
import { KpiCard } from '../components/KpiCard'

interface OverviewPageProps {
  bundle: DashboardBundle
  goldOnline: boolean
  onNavigate: (tab: TabId) => void
}

export function OverviewPage({ bundle, goldOnline, onNavigate }: OverviewPageProps) {
  const [vintage, setVintage] = useState<Vintage>('2026Q3')
  const [buildingType, setBuildingType] = useState<BuildingType>('TOTAL')
  const [natSeries, setNatSeries] = useState<PriceIndexRow[]>([])
  const [natSource, setNatSource] = useState<'live_api' | 'gold_snapshot'>('gold_snapshot')

  useEffect(() => {
    let active = true
    fetchPriceIndexSeries({
      area: 'NASIONAL',
      buildingType,
      vintage,
      goldOnline,
      bundle,
    }).then((res) => {
      if (!active) return
      setNatSeries(res.rows)
      setNatSource(res.source)
    })
    return () => {
      active = false
    }
  }, [vintage, buildingType, goldOnline, bundle])

  const latestNat = natSeries[natSeries.length - 1]
  const firstNat = natSeries[0]
  const cumChange =
    firstNat && latestNat ? ((latestNat.index_value / firstNat.index_value - 1) * 100) : null

  const blNat = bundle.fallback.backlog_national
  const b1_2026 = blNat.find((r) => r.observation_year === 2026 && r.backlog_type === 'backlog_1')
  const b1_2025 = blNat.find((r) => r.observation_year === 2025 && r.backlog_type === 'backlog_1')
  const b2_2026 = blNat.find((r) => r.observation_year === 2026 && r.backlog_type === 'backlog_2')
  const b2_2025 = blNat.find((r) => r.observation_year === 2025 && r.backlog_type === 'backlog_2')

  const supplySum = bundle.supply.summary
  const topCitiesByIndex = [...bundle.indicators.market_intelligence.city_indicators_2026Q3]
    .sort((a, b) => b.index_2026Q3_total - a.index_2026Q3_total)
    .slice(0, 8)
  const topCitiesByYoy = [...bundle.indicators.market_intelligence.city_indicators_2026Q3]
    .sort((a, b) => b.yoy_2026Q3_pct - a.yoy_2026Q3_pct)
    .slice(0, 8)

  return (
    <div className="space-y-6">
      {/* Page Hero Banner */}
      <div className="bg-gradient-to-br from-slate-900 via-slate-800 to-indigo-950 text-white rounded-2xl p-6 shadow-md">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-white/10 border border-white/15 text-[11px] font-medium text-indigo-200 mb-3">
              <span>Dashboard Publik · Layer Gold Tervalidasi</span>
              <span>•</span>
              <span>Basis Indeks 2018 = 100</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
              Indonesia Housing Market Intelligence
            </h1>
            <p className="text-sm text-slate-300 mt-1.5 leading-relaxed">
              Pemantauan pergerakan indeks harga properti primer (Bank Indonesia), kesenjangan
              kebutuhan &amp; kelayakan hunian (BPS), aktivitas proyek perumahan tercatat (BP
              Tapera), serta proyeksi indeks regional.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => onNavigate('market')}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-500 hover:bg-indigo-400 text-white text-xs font-semibold transition-colors cursor-pointer"
            >
              <span>Analisis 17 Kota</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => onNavigate('predict')}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white text-xs font-semibold border border-white/15 transition-colors cursor-pointer"
            >
              <span>Lihat Prediksi Indeks</span>
            </button>
          </div>
        </div>
      </div>

      {/* 4 Macro KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          title={`Indeks Nasional (${buildingType})`}
          value={latestNat ? fmtNum(latestNat.index_value, 2) : '—'}
          subtitle={`Indeks (2018=100) · Periode ${latestNat?.period ?? '—'} · Vintage ${vintage}`}
          badge={
            cumChange !== null
              ? `${fmtPct(cumChange, 2, true)} sejak ${firstNat?.period}`
              : 'Memuat...'
          }
          badgeTone="indigo"
          icon={<TrendingUp className="w-4 h-4 text-indigo-600" />}
          note="Bukan harga Rupiah"
        />

        <KpiCard
          title="Backlog 1 Nasional (2026)"
          value={fmtPct(b1_2026?.backlog_pct, 2)}
          subtitle={`${fmtHouseholds(b1_2026?.backlog_households_thousand)} — bukan milik sendiri`}
          badge={
            b1_2026 && b1_2025
              ? `${fmtNum(b1_2026.backlog_pct - b1_2025.backlog_pct, 2)} pp vs 2025`
              : undefined
          }
          badgeTone="amber"
          icon={<Home className="w-4 h-4 text-amber-600" />}
          note="Dipisah dari Backlog 2"
        />

        <KpiCard
          title="Backlog 2 Nasional (2026)"
          value={fmtPct(b2_2026?.backlog_pct, 2)}
          subtitle={`${fmtHouseholds(b2_2026?.backlog_households_thousand)} — rumah tidak layak huni`}
          badge={
            b2_2026 && b2_2025
              ? `${fmtNum(b2_2026.backlog_pct - b2_2025.backlog_pct, 2)} pp vs 2025`
              : undefined
          }
          badgeTone="rose"
          icon={<AlertTriangle className="w-4 h-4 text-rose-600" />}
          note="Dipisah dari Backlog 1"
        />

        <KpiCard
          title="Proyek Tapera Tercatat"
          value={fmtInt(supplySum.total_projects_recorded)}
          subtitle={`${fmtInt(supplySum.unique_developers)} pengembang · ${supplySum.provinces_covered} provinsi`}
          badge={`${fmtPct(supplySum.fresh_share_pct, 1)} segar (≤12 bln)`}
          badgeTone="emerald"
          icon={<Building2 className="w-4 h-4 text-emerald-600" />}
          note="Status tercatat · BUKAN stok"
        />
      </div>

      {/* National Trend Section */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-5">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Indeks Harga Properti Primer Nasional (2018=100)
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Rentang {firstNat?.period ?? '—'} – {latestNat?.period ?? '—'} ({natSeries.length}{' '}
              triwulan) · Sumber data:{' '}
              <span className="font-medium text-slate-700">
                {natSource === 'live_api' ? 'Live Gold API (/price-index)' : 'Gold Parquet Snapshot'}
              </span>
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs">
              {(['2026Q3', '2025Q3'] as Vintage[]).map((v) => (
                <button
                  key={v}
                  onClick={() => setVintage(v)}
                  className={`px-3 py-1 rounded-lg font-medium transition-all cursor-pointer ${
                    vintage === v
                      ? 'bg-white text-indigo-700 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  Vintage {v}
                </button>
              ))}
            </div>
            <select
              value={buildingType}
              onChange={(e) => setBuildingType(e.target.value as BuildingType)}
              className="text-xs font-medium bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              aria-label="Filter tipe bangunan"
            >
              <option value="TOTAL">Semua Tipe (TOTAL)</option>
              <option value="KECIL">Rumah Kecil / Sederhana</option>
              <option value="MENENGAH">Rumah Menengah</option>
              <option value="BESAR">Rumah Besar</option>
            </select>
          </div>
        </div>

        <div className="h-[290px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={natSeries} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="natGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#4f46e5" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="#4f46e5" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis
                dataKey="period"
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickLine={false}
                axisLine={{ stroke: '#cbd5e1' }}
                interval="preserveStartEnd"
                minTickGap={24}
              />
              <YAxis
                domain={['auto', 'auto']}
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickLine={false}
                axisLine={false}
                width={46}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  border: 'none',
                  borderRadius: '12px',
                  color: '#f8fafc',
                  fontSize: '12px',
                }}
                formatter={(value: number) => [`${fmtNum(value, 2)} (2018=100)`, `Indeks ${buildingType}`]}
                labelFormatter={(label) => `Periode ${label} · Vintage ${vintage}`}
              />
              <Area
                type="monotone"
                dataKey="index_value"
                stroke="#4f46e5"
                strokeWidth={2.5}
                fill="url(#natGradient)"
                activeDot={{ r: 5, fill: '#4f46e5', stroke: '#fff', strokeWidth: 2 }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-3 flex items-start gap-2 text-[11px] text-slate-500 bg-slate-50 border border-slate-100 rounded-xl px-3.5 py-2.5">
          <Info className="w-3.5 h-3.5 text-indigo-500 shrink-0 mt-0.5" />
          <span>
            Sejarah panjang (2018Q1/2019Q1 ke atas) hanya tersedia untuk seri{' '}
            <strong>NASIONAL</strong>. Seri 17 kota BI tersedia mulai <strong>2022Q2</strong>.
            Pertumbuhan harga nasional tidak tersedia pada tabel <code>gold_price_growth</code>{' '}
            sehingga ditampilkan per kota di tab <em>Harga &amp; Tren Regional</em>.
          </span>
        </div>
      </div>

      {/* Two Snapshot Comparison Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Top 8 Kota — Level Indeks Tertinggi (2026Q3)
              </h3>
              <p className="text-xs text-slate-500">
                Tipe TOTAL · Vintage 2026Q3 · Indeks (2018=100), tidak dirata-rata
              </p>
            </div>
            <button
              onClick={() => onNavigate('market')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 cursor-pointer"
            >
              Semua 17 kota →
            </button>
          </div>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topCitiesByIndex}
                layout="vertical"
                margin={{ top: 0, right: 20, left: 10, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                <XAxis type="number" domain={[100, 125]} tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis
                  type="category"
                  dataKey="area"
                  width={100}
                  tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(v: number) => [`${fmtNum(v, 2)} (2018=100)`, 'Indeks 2026Q3']}
                  contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
                />
                <Bar dataKey="index_2026Q3_total" radius={[0, 6, 6, 0]} barSize={18} fill="#4f46e5" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Top 8 Kota — Pertumbuhan YoY Tertinggi (2026Q3)
              </h3>
              <p className="text-xs text-slate-500">
                Pertumbuhan publikasi BI (`growth_value_pct`) · Tipe TOTAL · Vintage 2026Q3
              </p>
            </div>
            <button
              onClick={() => onNavigate('market')}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-800 cursor-pointer"
            >
              Detail tren →
            </button>
          </div>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={topCitiesByYoy}
                layout="vertical"
                margin={{ top: 0, right: 20, left: 10, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => `${v}%`}
                />
                <YAxis
                  type="category"
                  dataKey="area"
                  width={100}
                  tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(v: number) => [fmtPct(v, 2, true), 'Pertumbuhan YoY']}
                  contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
                />
                <Bar dataKey="yoy_2026Q3_pct" radius={[0, 6, 6, 0]} barSize={18}>
                  {topCitiesByYoy.map((entry) => (
                    <Cell
                      key={entry.area}
                      fill={entry.yoy_2026Q3_pct >= 1.5 ? '#059669' : '#0284c7'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* 3 Pillars Quick Takeaways */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <button
          onClick={() => onNavigate('market')}
          className="text-left bg-white border border-slate-200 hover:border-indigo-300 rounded-2xl p-5 transition-all cursor-pointer group"
        >
          <div className="text-xs font-bold uppercase tracking-wider text-indigo-600 mb-1.5">
            1. Market Intelligence
          </div>
          <p className="text-sm font-semibold text-slate-900 group-hover:text-indigo-700">
            Segmen rumah kecil/sederhana naik lebih cepat di 15 dari 17 kota
          </p>
          <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
            Batam (+24,91 poin), Padang (+19,14), dan Medan (+17,83) mencatat spread KECIL vs BESAR
            terlebar pada 2026Q3.
          </p>
        </button>

        <button
          onClick={() => onNavigate('policy')}
          className="text-left bg-white border border-slate-200 hover:border-amber-300 rounded-2xl p-5 transition-all cursor-pointer group"
        >
          <div className="text-xs font-bold uppercase tracking-wider text-amber-600 mb-1.5">
            2. Housing Policy Intelligence
          </div>
          <p className="text-sm font-semibold text-slate-900 group-hover:text-amber-700">
            Polarisasi jelas: Backlog 1 (urban) vs Backlog 2 (kualitas fisik)
          </p>
          <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
            Pengeluaran per kapita berkorelasi +0,614 dengan Backlog 1 (DKI Jakarta 39,36%) namun
            -0,491 dengan Backlog 2 (Papua Pegunungan 91,76%).
          </p>
        </button>

        <button
          onClick={() => onNavigate('supply')}
          className="text-left bg-white border border-slate-200 hover:border-emerald-300 rounded-2xl p-5 transition-all cursor-pointer group"
        >
          <div className="text-xs font-bold uppercase tracking-wider text-emerald-600 mb-1.5">
            3. Supply Tapera &amp; Governance
          </div>
          <p className="text-sm font-semibold text-slate-900 group-hover:text-emerald-700">
            99,04% proyek tercatat adalah rumah tapak; 47,5% berstatus stale
          </p>
          <p className="text-xs text-slate-500 mt-1.5 leading-relaxed">
            Cakupan penuh 38 provinsi &amp; 454/514 kab/kota berkode (termasuk mitigasi pemetaan
            Kep. Riau via dim_geo).
          </p>
        </button>
      </div>
    </div>
  )
}
