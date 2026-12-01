import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, Info, SlidersHorizontal } from 'lucide-react'
import type {
  BuildingType,
  DashboardBundle,
  GrowthType,
  PriceGrowthRow,
  PriceIndexRow,
  Vintage,
} from '../types/housing'
import { fetchPriceGrowthSeries, fetchPriceIndexSeries } from '../services/api'
import { fmtNum, fmtPct } from '../utils/format'

interface MarketPageProps {
  bundle: DashboardBundle
  goldOnline: boolean
}

type CompareMetric =
  | 'index_2026Q3_total'
  | 'yoy_2026Q3_pct'
  | 'qoq_2026Q3_pct'
  | 'cum_change_2022Q2_2026Q3_pct'
  | 'spread_kecil_minus_besar_idx'

const COMPARE_LABELS: Record<CompareMetric, { label: string; unit: string }> = {
  index_2026Q3_total: { label: 'Level Indeks 2026Q3 (2018=100)', unit: 'poin' },
  yoy_2026Q3_pct: { label: 'Pertumbuhan YoY 2026Q3 (%)', unit: '%' },
  qoq_2026Q3_pct: { label: 'Pertumbuhan QoQ 2026Q3 (%)', unit: '%' },
  cum_change_2022Q2_2026Q3_pct: { label: 'Perubahan Kumulatif 2022Q2–2026Q3 (%)', unit: '%' },
  spread_kecil_minus_besar_idx: { label: 'Spread Tipe KECIL − BESAR (2026Q3)', unit: 'poin' },
}

const AGGREGATE_AREAS = ['GABUNGAN 18 KOTA', 'JABODEBEK-BANTEN']

export function MarketPage({ bundle, goldOnline }: MarketPageProps) {
  const cities = bundle.indicators.market_intelligence.city_indicators_2026Q3
  const [selectedArea, setSelectedArea] = useState<string>('BANDUNG')
  const [vintage, setVintage] = useState<Vintage>('2026Q3')
  const [buildingType, setBuildingType] = useState<BuildingType>('TOTAL')
  const [growthType, setGrowthType] = useState<GrowthType>('yoy')
  const [compareMetric, setCompareMetric] = useState<CompareMetric>('yoy_2026Q3_pct')

  const [indexRows, setIndexRows] = useState<PriceIndexRow[]>([])
  const [growthRows, setGrowthRows] = useState<PriceGrowthRow[]>([])
  const [dataSource, setDataSource] = useState<'live_api' | 'gold_snapshot'>('gold_snapshot')

  useEffect(() => {
    let active = true
    Promise.all([
      fetchPriceIndexSeries({ area: selectedArea, buildingType, vintage, goldOnline, bundle }),
      fetchPriceGrowthSeries({
        area: selectedArea,
        buildingType,
        vintage,
        growthType,
        goldOnline,
        bundle,
      }),
    ]).then(([idxRes, groRes]) => {
      if (!active) return
      setIndexRows(idxRes.rows)
      setGrowthRows(groRes.rows)
      setDataSource(idxRes.source)
    })
    return () => {
      active = false
    }
  }, [selectedArea, buildingType, vintage, growthType, goldOnline, bundle])

  const combinedSeries = useMemo(() => {
    const gMap = new Map(growthRows.map((g) => [g.period, g]))
    return indexRows.map((r) => {
      const g = gMap.get(r.period)
      return {
        period: r.period,
        index_value: r.index_value,
        index_qc: r.qc_flag,
        growth_value_pct: g ? g.growth_value_pct : null,
        anomaly_flag: g?.anomaly_flag ?? 'none',
        anomaly_detail: g?.anomaly_detail ?? null,
        is_anomaly: g ? g.anomaly_flag !== 'none' : false,
      }
    })
  }, [indexRows, growthRows])

  const anomalyPoints = combinedSeries.filter((p) => p.is_anomaly)
  const carriedForwardCount = combinedSeries.filter((p) => p.index_qc === 'carried_forward').length
  const isMultiCityAggregate = AGGREGATE_AREAS.includes(selectedArea)

  const sortedComparison = useMemo(() => {
    return [...cities].sort((a, b) => b[compareMetric] - a[compareMetric])
  }, [cities, compareMetric])

  const activeCityMeta = cities.find((c) => c.area === selectedArea)

  return (
    <div className="space-y-6">
      {/* Filter Bar Wajib */}
      <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
            <SlidersHorizontal className="w-4 h-4 text-indigo-600" />
            <span>Filter Wajib Seri Harga BI</span>
            <span className="font-normal normal-case text-slate-400">
              ({dataSource === 'live_api' ? 'Live Gold API' : 'Gold Snapshot'})
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <select
              value={selectedArea}
              onChange={(e) => setSelectedArea(e.target.value)}
              className="text-xs font-semibold bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              aria-label="Pilih kota atau agregat"
            >
              <optgroup label="17 Kota Resmi BI (join_eligible=true)">
                {cities
                  .slice()
                  .sort((a, b) => a.area.localeCompare(b.area))
                  .map((c) => (
                    <option key={c.area} value={c.area}>
                      {c.area} ({c.geography_code})
                    </option>
                  ))}
              </optgroup>
              <optgroup label="Agregat Multi-Kota (Bukan Kota Tunggal)">
                {AGGREGATE_AREAS.map((a) => (
                  <option key={a} value={a}>
                    {a} [Agregat Multi-Kota]
                  </option>
                ))}
              </optgroup>
            </select>

            <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs">
              {(['2026Q3', '2025Q3'] as Vintage[]).map((v) => (
                <button
                  key={v}
                  onClick={() => setVintage(v)}
                  className={`px-2.5 py-1 rounded-lg font-medium cursor-pointer ${
                    vintage === v ? 'bg-white text-indigo-700 shadow-xs' : 'text-slate-600'
                  }`}
                >
                  {v}
                </button>
              ))}
            </div>

            <select
              value={buildingType}
              onChange={(e) => setBuildingType(e.target.value as BuildingType)}
              className="text-xs font-medium bg-white border border-slate-200 rounded-xl px-3 py-2 text-slate-700"
              aria-label="Pilih tipe bangunan"
            >
              <option value="TOTAL">Tipe TOTAL</option>
              <option value="KECIL">Tipe KECIL</option>
              <option value="MENENGAH">Tipe MENENGAH</option>
              <option value="BESAR">Tipe BESAR</option>
            </select>

            <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs">
              {(['yoy', 'qoq'] as GrowthType[]).map((gt) => (
                <button
                  key={gt}
                  onClick={() => setGrowthType(gt)}
                  className={`px-2.5 py-1 rounded-lg font-semibold uppercase cursor-pointer ${
                    growthType === gt ? 'bg-white text-emerald-700 shadow-xs' : 'text-slate-600'
                  }`}
                >
                  {gt}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Context Warnings (Multi-city / Samarinda Anomaly / Carried Forward) */}
        {(isMultiCityAggregate || anomalyPoints.length > 0 || carriedForwardCount > 0) && (
          <div className="mt-3 pt-3 border-t border-slate-100 flex flex-col gap-2">
            {isMultiCityAggregate && (
              <div className="flex items-start gap-2 text-xs text-indigo-800 bg-indigo-50 border border-indigo-200 rounded-xl px-3.5 py-2">
                <Info className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  <strong>{selectedArea}</strong> adalah{' '}
                  <code>series_type=multi_city_aggregate</code> (<code>geography_code=NULL</code>).
                  Tidak dipetakan ke satu kota tunggal dan tidak identik dengan agregat{' '}
                  <code>NASIONAL</code>.
                </span>
              </div>
            )}
            {anomalyPoints.length > 0 && (
              <div className="flex items-start gap-2 text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-3.5 py-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  <strong>⚠ Anomali Rebase 2002→2018 Terdeteksi ({selectedArea}):</strong>{' '}
                  terdapat {anomalyPoints.length} titik anomali pada periode{' '}
                  {anomalyPoints.map((a) => a.period).join(', ')} (
                  <code>is_forecasting_eligible=false</code>). Nilai publikasi BI dipertahankan
                  apa adanya dan ditandai merah pada grafik.
                </span>
              </div>
            )}
            {carriedForwardCount > 0 && (
              <div className="flex items-start gap-2 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-xl px-3.5 py-2">
                <Info className="w-4 h-4 shrink-0 mt-0.5" />
                <span>
                  Seri ini memiliki <strong>{carriedForwardCount}</strong> dari{' '}
                  {combinedSeries.length} triwulan bertanda <code>qc_flag=carried_forward</code>{' '}
                  (nilai indeks identik dengan triwulan sebelumnya).
                </span>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Main Composed Chart: Index + Growth for Selected Area */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Tren Indeks (2018=100) &amp; Pertumbuhan {growthType.toUpperCase()} — {selectedArea} (
              {buildingType})
            </h2>
            <p className="text-xs text-slate-500">
              Vintage {vintage} · Indeks pada sumbu kiri, Pertumbuhan {growthType.toUpperCase()} (%){' '}
              pada sumbu kanan
            </p>
          </div>
          {activeCityMeta && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-semibold">
                Rezim: {activeCityMeta.momentum_regime}
              </span>
              <span className="px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700 font-semibold tabular-nums">
                Kumulatif 22Q2–26Q3: {fmtPct(activeCityMeta.cum_change_2022Q2_2026Q3_pct, 2, true)}
              </span>
            </div>
          )}
        </div>

        <div className="h-[320px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={combinedSeries} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis
                dataKey="period"
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickLine={false}
                axisLine={{ stroke: '#cbd5e1' }}
              />
              <YAxis
                yAxisId="left"
                domain={['auto', 'auto']}
                tick={{ fontSize: 11, fill: '#4f46e5' }}
                axisLine={false}
                tickLine={false}
                width={48}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                tick={{ fontSize: 11, fill: '#059669' }}
                tickFormatter={(v) => `${v}%`}
                axisLine={false}
                tickLine={false}
                width={46}
              />
              <ReferenceLine yAxisId="right" y={0} stroke="#94a3b8" strokeDasharray="3 3" />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  border: 'none',
                  borderRadius: '12px',
                  color: '#f8fafc',
                  fontSize: '12px',
                }}
                formatter={(value: number, name: string) => {
                  if (name === 'index_value') return [`${fmtNum(value, 2)} (2018=100)`, 'Indeks']
                  return [fmtPct(value, 2, true), `Pertumbuhan ${growthType.toUpperCase()}`]
                }}
              />
              <Bar yAxisId="right" dataKey="growth_value_pct" barSize={16} radius={[4, 4, 0, 0]}>
                {combinedSeries.map((entry) => (
                  <Cell
                    key={entry.period}
                    fill={
                      entry.is_anomaly
                        ? '#e11d48'
                        : (entry.growth_value_pct ?? 0) >= 0
                          ? '#10b981'
                          : '#f59e0b'
                    }
                    fillOpacity={entry.is_anomaly ? 0.95 : 0.65}
                  />
                ))}
              </Bar>
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="index_value"
                stroke="#4f46e5"
                strokeWidth={2.5}
                dot={(props: { cx?: number; cy?: number; payload?: { index_qc?: string; is_anomaly?: boolean } }) => {
                  const { cx, cy, payload } = props
                  if (cx === undefined || cy === undefined) return <g />
                  if (payload?.is_anomaly) {
                    return <circle cx={cx} cy={cy} r={6} fill="#e11d48" stroke="#fff" strokeWidth={2} />
                  }
                  if (payload?.index_qc === 'carried_forward') {
                    return <circle cx={cx} cy={cy} r={4} fill="#f59e0b" stroke="#fff" strokeWidth={1.5} />
                  }
                  return <circle cx={cx} cy={cy} r={3.5} fill="#4f46e5" />
                }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-3 flex flex-wrap gap-4 text-[11px] text-slate-500">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-0.5 bg-indigo-600 inline-block" /> Garis Indeks (2018=100)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-xs bg-emerald-500/70 inline-block" /> Pertumbuhan
            Positif
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" /> Titik
            carried_forward
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-600 inline-block" /> Anomali Rebase
            (⚠)
          </span>
        </div>
      </div>

      {/* 17-City Comparison Bar Chart */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Perbandingan 17 Kota BI — {COMPARE_LABELS[compareMetric].label}
            </h2>
            <p className="text-xs text-slate-500">
              Vintage 2026Q3 · Tipe TOTAL · Klik batang/baris tabel untuk mengganti kota aktif di
              grafik tren
            </p>
          </div>
          <select
            value={compareMetric}
            onChange={(e) => setCompareMetric(e.target.value as CompareMetric)}
            className="text-xs font-medium bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-800"
            aria-label="Pilih metrik perbandingan kota"
          >
            {Object.entries(COMPARE_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v.label}
              </option>
            ))}
          </select>
        </div>

        <div className="h-[440px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={sortedComparison}
              layout="vertical"
              margin={{ top: 4, right: 28, left: 16, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
              <XAxis
                type="number"
                domain={compareMetric === 'index_2026Q3_total' ? [100, 125] : ['auto', 'auto']}
                tick={{ fontSize: 11, fill: '#64748b' }}
              />
              <YAxis
                type="category"
                dataKey="area"
                width={118}
                tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
                tickLine={false}
              />
              <Tooltip
                formatter={(v: number) => [
                  COMPARE_LABELS[compareMetric].unit === '%'
                    ? fmtPct(v, 2, true)
                    : `${fmtNum(v, 2)} poin`,
                  COMPARE_LABELS[compareMetric].label,
                ]}
                contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
              />
              <Bar
                dataKey={compareMetric}
                barSize={16}
                radius={[0, 5, 5, 0]}
                onClick={(data) => {
                  if (data?.area) setSelectedArea(data.area)
                }}
                className="cursor-pointer"
              >
                {sortedComparison.map((c) => (
                  <Cell
                    key={c.area}
                    fill={
                      c.area === selectedArea
                        ? '#4f46e5'
                        : c[compareMetric] < 0
                          ? '#e11d48'
                          : '#38bdf8'
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Interactive 17-City Scorecard Table */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="mb-3">
          <h2 className="text-base font-bold text-slate-900">
            Scorecard Indikator Harga &amp; Momentum 17 Kota BI (2026Q3 · TOTAL)
          </h2>
          <p className="text-xs text-slate-500">
            Klik salah satu baris untuk memuat grafik historis kota tersebut. Tidak ada baris
            rata-rata indeks antar kota (sesuai aturan non-additive).
          </p>
        </div>

        <div className="overflow-x-auto border border-slate-200 rounded-xl">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-3 py-2.5 font-semibold">Kota</th>
                <th className="px-3 py-2.5 font-semibold text-right">Indeks 26Q3</th>
                <th className="px-3 py-2.5 font-semibold text-right">YoY</th>
                <th className="px-3 py-2.5 font-semibold text-right">QoQ</th>
                <th className="px-3 py-2.5 font-semibold text-right">Kum. 22Q2–26Q3</th>
                <th className="px-3 py-2.5 font-semibold text-right">Spread Kecil−Besar</th>
                <th className="px-3 py-2.5 font-semibold text-right">Vol. QoQ</th>
                <th className="px-3 py-2.5 font-semibold text-right">Carried Fwd</th>
                <th className="px-3 py-2.5 font-semibold">Rezim Momentum</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cities.map((c) => {
                const selected = c.area === selectedArea
                const regimeClass = c.momentum_regime.startsWith('Menguat')
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : c.momentum_regime.startsWith('Terkontraksi')
                    ? 'bg-rose-50 text-rose-700 border-rose-200'
                    : 'bg-slate-100 text-slate-700 border-slate-200'
                return (
                  <tr
                    key={c.area}
                    onClick={() => setSelectedArea(c.area)}
                    className={`cursor-pointer transition-colors ${
                      selected ? 'bg-indigo-50/80' : 'hover:bg-slate-50'
                    }`}
                  >
                    <td className="px-3 py-2.5 font-semibold text-slate-900 whitespace-nowrap">
                      <span>{c.area}</span>
                      {c.has_source_anomaly && (
                        <span
                          title="Memiliki 16 baris anomali rebase 2002->2018"
                          className="ml-1.5 text-rose-600 font-bold"
                        >
                          ⚠
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums font-semibold text-slate-900">
                      {fmtNum(c.index_2026Q3_total, 2)}
                    </td>
                    <td
                      className={`px-3 py-2.5 text-right tabular-nums font-semibold ${
                        c.yoy_2026Q3_pct >= 1.5
                          ? 'text-emerald-700'
                          : c.yoy_2026Q3_pct < 0
                            ? 'text-rose-600'
                            : 'text-slate-700'
                      }`}
                    >
                      {fmtPct(c.yoy_2026Q3_pct, 2, true)}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-700">
                      {fmtPct(c.qoq_2026Q3_pct, 2, true)}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-700">
                      {fmtPct(c.cum_change_2022Q2_2026Q3_pct, 2, true)}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-700">
                      {c.spread_kecil_minus_besar_idx > 0 ? '+' : ''}
                      {fmtNum(c.spread_kecil_minus_besar_idx, 2)}
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-500">
                      {fmtNum(c.qoq_volatility_std_pp, 2)} pp
                    </td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-slate-500">
                      {fmtPct(c.carried_forward_share_pct, 1)}
                    </td>
                    <td className="px-3 py-2.5 whitespace-nowrap">
                      <span
                        className={`inline-flex px-2 py-0.5 rounded-full text-[11px] font-medium border ${regimeClass}`}
                      >
                        {c.momentum_regime}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
