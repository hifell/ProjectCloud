import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, Info } from 'lucide-react'
import type {
  BuildingType,
  DashboardBundle,
  MultiHorizonForecastBundle,
  PriceIndexRow,
} from '../types/housing'
import { fetchMultiHorizonForecast, fetchPriceIndexSeries } from '../services/api'
import {
  fmtNum,
  fmtPct,
  fmtPeriodIndo,
  fmtPeriodShort,
  fmtRupiahJuta,
  titleCaseRegion,
} from '../utils/format'
import { HowToReadBox } from '../components/HowToReadBox'

interface Props {
  bundle: DashboardBundle
  goldOnline: boolean
  predictOnline: boolean
}

const PRESET_PRICES_JUTA = [
  { label: 'Rp 200 Jt', value: 200 },
  { label: 'Rp 350 Jt', value: 350 },
  { label: 'Rp 500 Jt', value: 500 },
  { label: 'Rp 1 M', value: 1000 },
]

export function PriceForecastPage({ bundle, goldOnline, predictOnline }: Props) {
  const cities = useMemo(
    () =>
      [...bundle.indicators.market_intelligence.city_indicators_2026Q3].sort((a, b) =>
        a.geography_name.localeCompare(b.geography_name),
      ),
    [bundle],
  )

  const [selectedArea, setSelectedArea] = useState<string>('BANDUNG')
  const [buildingType, setBuildingType] = useState<BuildingType>('TOTAL')
  const [simNowJuta, setSimNowJuta] = useState<number>(350)
  const [rankMode, setRankMode] = useState<'yoy' | 'index'>('yoy')

  const [histRows, setHistRows] = useState<PriceIndexRow[]>([])
  const [forecast, setForecast] = useState<MultiHorizonForecastBundle | null>(null)
  const [loading, setLoading] = useState<boolean>(false)

  const cityMeta = useMemo(
    () => cities.find((c) => c.area === selectedArea) ?? cities[0],
    [cities, selectedArea],
  )

  const isSamarinda = cityMeta?.area === 'SAMARINDA'

  useEffect(() => {
    if (!cityMeta) return
    let active = true
    setLoading(true)

    fetchPriceIndexSeries({
      area: cityMeta.area,
      buildingType,
      vintage: '2026Q3',
      goldOnline,
      bundle,
    })
      .then(async ({ rows }) => {
        if (!active) return
        setHistRows(rows)
        if (cityMeta.area === 'SAMARINDA') {
          setForecast(null)
          return
        }
        const fc = await fetchMultiHorizonForecast({
          geographyCode: cityMeta.geography_code,
          area: cityMeta.area,
          geographyName: cityMeta.geography_name,
          buildingType,
          predictOnline,
          historicalRows: rows,
        })
        if (!active) return
        setForecast(fc)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [cityMeta, buildingType, goldOnline, predictOnline, bundle])

  const latestRow = histRows[histRows.length - 1]
  const currentIndex = latestRow?.index_value ?? cityMeta?.index_2026Q3_total ?? 110

  const h1 = forecast?.forecasts.find((f) => f.horizon === 1)
  const h4 = forecast?.forecasts.find((f) => f.horizon === 4)

  const pctChangeH4 =
    h4 && currentIndex > 0 ? ((h4.forecast_index - currentIndex) / currentIndex) * 100 : null

  const simNextYearJuta =
    pctChangeH4 !== null ? simNowJuta * (1 + pctChangeH4 / 100) : null
  const simDiffJuta = simNextYearJuta !== null ? simNextYearJuta - simNowJuta : null

  const chartData = useMemo(() => {
    if (histRows.length === 0) return []
    const originPeriod = forecast?.forecasts[0]?.source_period
    let sliceStart = Math.max(0, histRows.length - 14)
    if (originPeriod) {
      const idx = histRows.findIndex((r) => r.period === originPeriod)
      if (idx >= 0 && idx < sliceStart) sliceStart = idx
    }
    const recentHist = histRows.slice(sliceStart)

    const points: Array<{ period: string; label: string; aktual?: number; prediksi?: number }> =
      recentHist.map((r) => ({
        period: r.period,
        label: fmtPeriodShort(r.period),
        aktual: r.index_value,
      }))

    if (forecast && !isSamarinda && points.length > 0) {
      const anchor =
        (originPeriod && points.find((p) => p.period === originPeriod)) ||
        points[points.length - 1]
      if (anchor?.aktual !== undefined) anchor.prediksi = anchor.aktual

      for (const f of forecast.forecasts) {
        const existing = points.find((p) => p.period === f.forecast_period)
        const val = Number(f.forecast_index.toFixed(2))
        if (existing) existing.prediksi = val
        else points.push({ period: f.forecast_period, label: fmtPeriodShort(f.forecast_period), prediksi: val })
      }
    }
    return points.sort((a, b) => a.period.localeCompare(b.period))
  }, [histRows, forecast, isSamarinda])

  const rankedCities = useMemo(() => {
    const arr = cities.map((c) => {
      const val = rankMode === 'yoy' ? c.yoy_2026Q3_pct : c.index_2026Q3_total
      return {
        name: c.has_source_anomaly ? `${titleCaseRegion(c.area)}*` : titleCaseRegion(c.area),
        area: c.area,
        val,
        labelText: rankMode === 'yoy' ? fmtPct(c.yoy_2026Q3_pct, 2, true) : fmtNum(c.index_2026Q3_total, 1),
      }
    })
    return arr.sort((a, b) => b.val - a.val)
  }, [cities, rankMode])

  const yoyDomain = useMemo<[number | string, number | string]>(() => {
    if (rankMode === 'index') return [100, 126]
    const vals = rankedCities.map((c) => c.val)
    return [Math.floor(Math.min(...vals, 0) - 1), Math.ceil(Math.max(...vals, 0) + 1)]
  }, [rankedCities, rankMode])

  const barDomainFormatter = (v: number) => (rankMode === 'yoy' ? `${v.toFixed(1)}%` : `${v.toFixed(0)}`)

  return (
    <div className="space-y-6 max-w-6xl mx-auto px-4 sm:px-6 py-6">
      
      {/* 1. HEADER (Rata Kiri, Tegas, Tanpa Kotak) */}
      <section className="border-b border-slate-200 pb-6">
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-slate-900 leading-tight">
          Cek Harga Rumah &amp; Perkiraan 1 Tahun ke Depan
        </h1>
        <p className="mt-2 text-base text-slate-600">
          Pilih kota dan tipe rumah untuk simulasi harga Rupiah serta perkiraan tren di masa depan.
        </p>
      </section>

      {/* 2. FILTER & VERDICT (Satu Card Putih Besar) */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label htmlFor="city-select" className="mb-2 block text-sm font-semibold text-slate-700">Pilih Kota</label>
            <select
              id="city-select"
              value={selectedArea}
              onChange={(e) => setSelectedArea(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-4 py-3 text-base font-medium text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none cursor-pointer transition-all"
            >
              {cities.map((c) => (
                <option key={c.area} value={c.area}>
                  {titleCaseRegion(c.area)} {c.has_source_anomaly ? '*' : ''}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="type-select" className="mb-2 block text-sm font-semibold text-slate-700">Tipe Rumah</label>
            <select
              id="type-select"
              value={buildingType}
              onChange={(e) => setBuildingType(e.target.value as BuildingType)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-4 py-3 text-base font-medium text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none cursor-pointer transition-all"
            >
              <option value="TOTAL">Semua Tipe</option>
              <option value="KECIL">Kecil (≤36)</option>
              <option value="MENENGAH">Menengah (36–70)</option>
              <option value="BESAR">Besar (&gt;70)</option>
            </select>
          </div>
        </div>

        {/* Verdict Ringkas */}
        {cityMeta && (
          <div className="rounded-lg bg-blue-50 px-5 py-4">
            <p className="text-base text-slate-800 leading-relaxed">
              Di <strong>{titleCaseRegion(cityMeta.area)}</strong>, harga 1 tahun terakhir <strong className="text-blue-800">{cityMeta.yoy_2026Q3_pct >= 0 ? 'naik' : 'turun'} {fmtPct(Math.abs(cityMeta.yoy_2026Q3_pct), 2)}</strong>.
              {!isSamarinda && pctChangeH4 !== null && (
                <> Tahun depan diprediksi <strong className="text-violet-700">{pctChangeH4 >= 0 ? 'naik' : 'turun'} {fmtPct(Math.abs(pctChangeH4), 2)}</strong>.</>
              )}
            </p>
          </div>
        )}

        {/* Warning (Jika Ada) */}
        {isSamarinda && (
          <div className="flex items-start gap-3 rounded-lg bg-amber-50 px-5 py-4 text-amber-900">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
            <p className="text-sm"><strong>Samarinda:</strong> Data memiliki penyesuaian teknis. Perkiraan tidak ditampilkan.</p>
          </div>
        )}
        {!isSamarinda && h1?.is_stale_origin && (
          <div className="flex items-start gap-3 rounded-lg bg-sky-50 px-5 py-4 text-sky-900">
            <Info className="mt-0.5 h-5 w-5 shrink-0 text-sky-600" />
            <p className="text-sm">Data terakhir tercatat <strong>{fmtPeriodIndo(h1.source_period)}</strong>. Perkiraan dihitung dari periode tersebut.</p>
          </div>
        )}
      </section>

      {/* 3. KALKULATOR & HASIL (Menyatu dalam 1 Card) */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="mb-6">
          <h2 className="text-xl font-bold text-slate-900">Simulasi Harga Rumah (2026 → 2027)</h2>
          <p className="mt-1 text-sm text-slate-500">Pilih harga properti saat ini untuk melihat estimasi nilainya tahun depan.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center">
          {/* Kiri: Input */}
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold text-slate-700">Harga Saat Ini:</span>
              <span className="text-2xl font-bold text-blue-800">{fmtRupiahJuta(simNowJuta)}</span>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {PRESET_PRICES_JUTA.map((preset) => (
                <button
                  key={preset.value}
                  type="button"
                  aria-pressed={simNowJuta === preset.value}
                  onClick={() => setSimNowJuta(preset.value)}
                  className={`rounded-lg border px-4 py-3 text-sm font-semibold transition-all ${
                    simNowJuta === preset.value
                      ? 'border-blue-600 bg-blue-50 text-blue-800'
                      : 'border-slate-200 bg-white text-slate-600 hover:border-blue-300 hover:bg-slate-50'
                  }`}
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div>
              <label htmlFor="sim-range" className="sr-only">Geser harga rumah</label>
              <input
                id="sim-range"
                type="range"
                min={150}
                max={2000}
                step={25}
                value={simNowJuta}
                onChange={(e) => setSimNowJuta(Number(e.target.value))}
                className="h-2.5 w-full cursor-pointer appearance-none rounded-full bg-slate-200 accent-blue-700"
              />
              <div className="mt-2 flex justify-between text-xs font-medium text-slate-500">
                <span>150 jt</span>
                <span>500 jt</span>
                <span>1 M</span>
                <span>2 M</span>
              </div>
            </div>
          </div>

          {/* Kanan: Hasil */}
          <div className="rounded-xl bg-violet-50 p-6 border border-violet-100 flex flex-col justify-center items-center text-center">
            <div className="text-sm font-bold text-violet-800 uppercase tracking-wide mb-2">
              Perkiraan {fmtPeriodIndo(h4?.forecast_period || '2027Q3')}
            </div>
            {simNextYearJuta !== null && simDiffJuta !== null && !isSamarinda ? (
              <>
                <div className="text-4xl font-extrabold text-violet-800 mb-3">
                  ~{fmtRupiahJuta(simNextYearJuta)}
                </div>
                <div className="text-sm font-semibold text-violet-900 bg-white/60 px-3 py-1.5 rounded-full">
                  Selisih: {simDiffJuta >= 0 ? '+' : ''}{fmtRupiahJuta(simDiffJuta)} ({fmtPct(pctChangeH4, 2, true)})
                </div>
              </>
            ) : (
              <p className="text-sm text-violet-700 mt-2">Simulasi tidak tersedia untuk kota ini.</p>
            )}
          </div>
        </div>
      </section>

      {/* 4. GRAFIK TREN (Lebar Penuh) */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Tren Harga: {titleCaseRegion(cityMeta?.area)}</h2>
            <p className="mt-1 text-sm text-slate-500">Garis biru adalah data aktual, garis ungu adalah perkiraan.</p>
          </div>
          {loading && <span className="text-sm font-bold text-blue-600 animate-pulse">Memuat data...</span>}
        </div>

        <div className="h-[320px] w-full" role="img" aria-label="Grafik garis prediksi harga rumah">
          {loading && histRows.length === 0 ? (
             <div className="flex h-full items-center justify-center rounded-lg bg-slate-50 text-sm font-medium text-slate-400">Memuat grafik...</div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 20, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} dy={10} />
                <YAxis domain={[(min: number) => Math.floor(min - 1), (max: number) => Math.ceil(max + 1)]} tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ borderRadius: '8px', border: '1px solid #CBD5E1' }} formatter={(value: number, name: string) => [`Indeks ${fmtNum(value, 2)}`, name]} />
                <Legend wrapperStyle={{ fontSize: '13px', paddingTop: '15px' }} iconType="circle" />
                <ReferenceLine y={currentIndex} stroke="#94A3B8" strokeDasharray="3 3" label={{ value: 'Saat ini', position: 'insideTopRight', fill: '#64748B', fontSize: 11 }} />
                <Line type="monotone" dataKey="aktual" name="Aktual (BI)" stroke="#2563EB" strokeWidth={3} dot={{ r: 4, fill: '#2563EB' }} connectNulls={false} />
                {!isSamarinda && <Line type="monotone" dataKey="prediksi" name="Prediksi" stroke="#7C3AED" strokeWidth={3} strokeDasharray="6 4" dot={{ r: 5, fill: '#7C3AED' }} connectNulls={false} />}
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <HowToReadBox>
          Garis <strong className="text-blue-700">biru</strong> adalah data historis. Garis <strong className="text-violet-700">violet putus-putus</strong> adalah estimasi prediksi hingga 1 tahun ke depan.
        </HowToReadBox>
      </section>

      {/* 5. PERBANDINGAN 17 KOTA */}
      <section className="rounded-xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Perbandingan 17 Kota Besar</h2>
            <p className="mt-1 text-sm text-slate-500">Klik salah satu batang untuk mengganti kota di atas.</p>
          </div>
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
            <button
              aria-pressed={rankMode === 'yoy'}
              onClick={() => setRankMode('yoy')}
              className={`rounded-md px-4 py-2 text-sm font-semibold transition-all ${rankMode === 'yoy' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-800'}`}
            >
              Kenaikan (%)
            </button>
            <button
              aria-pressed={rankMode === 'index'}
              onClick={() => setRankMode('index')}
              className={`rounded-md px-4 py-2 text-sm font-semibold transition-all ${rankMode === 'index' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-800'}`}
            >
              Level Indeks
            </button>
          </div>
        </div>

        <div className="h-[450px] w-full" role="img" aria-label="Grafik batang perbandingan kota">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rankedCities} layout="vertical" margin={{ top: 0, right: 80, left: 10, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E2E8F0" />
              <XAxis type="number" domain={yoyDomain} tick={{ fontSize: 12, fill: '#64748B' }} tickFormatter={barDomainFormatter} tickLine={false} axisLine={false} />
              <YAxis type="category" dataKey="name" width={140} tick={{ fontSize: 13, fill: '#1E293B', fontWeight: 600 }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ borderRadius: '8px', border: '1px solid #CBD5E1' }} formatter={(value: number) => [rankMode === 'yoy' ? `${fmtPct(value, 2, true)} YoY` : `Indeks ${fmtNum(value, 2)}`, rankMode === 'yoy' ? 'Kenaikan' : 'Level']} />
              <Bar dataKey="val" radius={[0, 4, 4, 0]} cursor="pointer" onClick={(entry) => entry?.area && setSelectedArea(entry.area)}>
                {rankedCities.map((entry) => (
                  <Cell key={entry.area} fill={entry.area === selectedArea ? '#1D4ED8' : '#93C5FD'} />
                ))}
                <LabelList dataKey="labelText" position="right" style={{ fontSize: '13px', fontWeight: 700, fill: '#1E293B' }} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Batang <strong className="text-blue-800">biru tua</strong> adalah kota pilihan Anda, sedangkan <strong className="text-blue-400">biru muda</strong> adalah pembanding. <em>*Samarinda memiliki catatan teknis.</em>
        </HowToReadBox>
      </section>
    </div>
  )
}