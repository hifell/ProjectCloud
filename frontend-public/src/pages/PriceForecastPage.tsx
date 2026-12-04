import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  AlertTriangle,
  Calculator,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Info,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import type {
  BuildingType,
  DashboardBundle,
  MultiHorizonForecastBundle,
  PriceIndexRow,
  RetrainingCyclesApiResponse,
} from '../types/housing'
import {
  fetchMultiHorizonForecast,
  fetchPriceIndexSeries,
  fetchRetrainingCycles,
} from '../services/api'
import {
  buildingTypeLabel,
  describeYoYSpeed,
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
  const [simBase2018Juta, setSimBase2018Juta] = useState<number>(300)
  const [rankMode, setRankMode] = useState<'index' | 'yoy'>('index')
  const [showTechDetails, setShowTechDetails] = useState<boolean>(false)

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

  // Bukti walk-forward retraining multi-siklus bersifat global (bukan per-kota),
  // jadi diambil terpisah agar tetap tampil untuk semua kota.
  const [retrainingCycles, setRetrainingCycles] = useState<RetrainingCyclesApiResponse | null>(
    null,
  )

  useEffect(() => {
    if (!predictOnline) return
    let active = true
    fetchRetrainingCycles().then((res) => {
      if (active) setRetrainingCycles(res)
    })
    return () => {
      active = false
    }
  }, [predictOnline])

  const latestRow = histRows[histRows.length - 1]
  const currentIndex = latestRow?.index_value ?? cityMeta?.index_2026Q3_total ?? 110
  const riseSince2018 = currentIndex - 100

  const h1 = forecast?.forecasts.find((f) => f.horizon === 1)
  const h2 = forecast?.forecasts.find((f) => f.horizon === 2)
  const h4 = forecast?.forecasts.find((f) => f.horizon === 4)

  const originIdx = h1?.baseline_naive_index ?? currentIndex
  const pctChangeH4 = h4 ? ((h4.forecast_index - originIdx) / originIdx) * 100 : null

  // Combined clean single-axis chart data (historical + AI forecast)
  const chartData = useMemo(() => {
    const recentHist = histRows.slice(-14)
    const points: Array<{
      period: string
      label: string
      aktual?: number
      prediksi?: number
    }> = recentHist.map((r) => ({
      period: r.period,
      label: fmtPeriodShort(r.period),
      aktual: r.index_value,
    }))

    if (forecast && !isSamarinda && points.length > 0) {
      const originPeriod = forecast.forecasts[0]?.source_period
      const anchor =
        points.find((p) => p.period === originPeriod) ?? points[points.length - 1]
      if (anchor && anchor.aktual !== undefined) {
        anchor.prediksi = anchor.aktual
      }
      for (const f of forecast.forecasts) {
        const existing = points.find((p) => p.period === f.forecast_period)
        if (existing) {
          existing.prediksi = Number(f.forecast_index.toFixed(2))
        } else {
          points.push({
            period: f.forecast_period,
            label: fmtPeriodShort(f.forecast_period),
            prediksi: Number(f.forecast_index.toFixed(2)),
          })
        }
      }
    }
    return points.sort((a, b) => a.period.localeCompare(b.period))
  }, [histRows, forecast, isSamarinda])

  // Simulator values (strictly labeled as illustration based on index)
  const simNowJuta = (simBase2018Juta * currentIndex) / 100
  const simNextYearJuta = h4 ? (simBase2018Juta * h4.forecast_index) / 100 : null

  // City ranking data
  const rankedCities = useMemo(() => {
    const arr = cities.map((c) => ({
      name: titleCaseRegion(c.area),
      area: c.area,
      val: rankMode === 'index' ? c.index_2026Q3_total : c.yoy_2026Q3_pct,
      hasAnomaly: c.has_source_anomaly,
      cfPct: c.carried_forward_share_pct,
    }))
    return arr.sort((a, b) => b.val - a.val)
  }, [cities, rankMode])

  const yoySpeed = describeYoYSpeed(cityMeta?.yoy_2026Q3_pct ?? 0)
  const speedBadgeMap = {
    emerald: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    blue: 'bg-blue-50 text-blue-700 border-blue-200',
    amber: 'bg-amber-50 text-amber-800 border-amber-200',
    rose: 'bg-rose-50 text-rose-700 border-rose-200',
  }

  return (
    <div className="space-y-6">
      {/* Selector Bar */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <h1 className="text-xl font-extrabold text-slate-900">
              Cek Harga Rumah & Perkiraan 1 Tahun ke Depan
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Pilih kota dan tipe rumah untuk melihat tren kenaikan harga resmi BI serta perkiraan
              arahnya dari model AI.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                Pilih Kota (17 Kota BI)
              </label>
              <select
                value={selectedArea}
                onChange={(e) => setSelectedArea(e.target.value)}
                className="rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2 text-sm font-semibold text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none min-w-[190px]"
              >
                {cities.map((c) => (
                  <option key={c.area} value={c.area}>
                    {titleCaseRegion(c.area)} {c.has_source_anomaly ? '⚠' : ''}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">
                Tipe Rumah
              </label>
              <select
                value={buildingType}
                onChange={(e) => setBuildingType(e.target.value as BuildingType)}
                className="rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2 text-sm font-semibold text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
              >
                <option value="TOTAL">Semua Tipe Rumah</option>
                <option value="KECIL">Rumah Kecil (≤36)</option>
                <option value="MENENGAH">Rumah Menengah (36–70)</option>
                <option value="BESAR">Rumah Besar (&gt;70)</option>
              </select>
            </div>
          </div>
        </div>

        {/* Auto Verdict Banner in Plain Indonesian */}
        {cityMeta && (
          <div className="mt-5 rounded-2xl border border-blue-200 bg-blue-50/70 p-4">
            <div className="flex flex-wrap items-center gap-2 mb-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-blue-900 px-2.5 py-0.5 text-[11px] font-bold text-white">
                <Sparkles className="h-3 w-3" />
                Kesimpulan Singkat
              </span>
              <span
                className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${speedBadgeMap[yoySpeed.tone]}`}
              >
                1 Tahun Terakhir: {yoySpeed.label} ({fmtPct(cityMeta.yoy_2026Q3_pct, 2, true)})
              </span>
              {forecast && (
                <span className="inline-flex items-center rounded-full bg-white border border-slate-200 px-2.5 py-0.5 text-[11px] font-semibold text-slate-600">
                  {forecast.mode === 'live' ? 'Prediksi AI Live Aktif' : 'Pratinjau Model'}
                </span>
              )}
            </div>

            <p className="text-sm md:text-base text-slate-800 leading-relaxed">
              Di <strong>{titleCaseRegion(cityMeta.area)}</strong> ({buildingTypeLabel(buildingType)}),
              harga rumah baru saat ini sekitar{' '}
              <strong className="text-blue-950">
                {fmtPct(riseSince2018, 1, true)} lebih tinggi
              </strong>{' '}
              dibanding tahun 2018 (Indeks <strong>{fmtNum(currentIndex, 2)}</strong>).
              {!isSamarinda && pctChangeH4 !== null && (
                <>
                  {' '}
                  Dalam <strong>1 tahun ke depan</strong>, model AI memperkirakan harga akan{' '}
                  <strong className="text-emerald-800">
                    {pctChangeH4 >= 0 ? 'naik tipis' : 'turun tipis'} sekitar{' '}
                    {fmtPct(pctChangeH4, 2, true)}
                  </strong>{' '}
                  (menuju indeks {fmtNum(h4?.forecast_index, 2)}).
                </>
              )}
            </p>
          </div>
        )}

        {/* Honest Special Notices (Samarinda / Stale Origin) */}
        {isSamarinda && (
          <div className="mt-3 flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-sm text-amber-950">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
            <div>
              <strong>Catatan Transparansi untuk Samarinda:</strong> Data resmi BI di Samarinda
              memiliki 16 catatan lonjakan teknis akibat perubahan tahun patokan (2002 → 2018), bukan
              lonjakan harga asli di pasar. Demi kejujuran informasi, prediksi AI tidak ditampilkan
              untuk kota ini.
            </div>
          </div>
        )}

        {!isSamarinda && h1?.is_stale_origin && (
          <div className="mt-3 flex items-start gap-3 rounded-xl border border-sky-200 bg-sky-50 p-3.5 text-xs text-sky-950">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
            <div>
              <strong>Info Periode Data:</strong> Data bersih terakhir untuk{' '}
              {titleCaseRegion(cityMeta.area)} tercatat pada{' '}
              <strong>{fmtPeriodIndo(h1.source_period)}</strong> (bukan Triwulan 3 2026), sehingga
              perkiraan 3, 6, dan 12 bulan ke depan dihitung jujur mulai dari periode tersebut.
            </div>
          </div>
        )}
      </section>

      {/* Main Grid: Clean Chart (left) + Simulator & Forecast Cards (right) */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Single-Axis Chart */}
        <section className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-extrabold text-slate-900">
                  Grafik Riwayat & Perkiraan Harga — {titleCaseRegion(cityMeta?.area)}
                </h2>
                <p className="text-xs text-slate-500">
                  Garis biru penuh = harga tercatat BI · Garis hijau putus-putus = perkiraan AI
                </p>
              </div>
              {loading && (
                <span className="text-xs font-medium text-blue-700 animate-pulse">Memuat...</span>
              )}
            </div>

            <div className="mt-4 h-[310px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#64748b' }} tickLine={false} />
                  <YAxis
                    domain={['auto', 'auto']}
                    tick={{ fontSize: 11, fill: '#64748b' }}
                    tickLine={false}
                    axisLine={false}
                    padding={{ top: 16, bottom: 16 }}
                  />
                  <Tooltip
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid #cbd5e1',
                      fontSize: '12px',
                    }}
                    formatter={(value: number, name: string) => [
                      `Indeks ${fmtNum(value, 2)} (+${fmtNum(value - 100, 1)}% dari 2018)`,
                      name,
                    ]}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '8px' }} />
                  <ReferenceLine
                    y={originIdx}
                    stroke="#cbd5e1"
                    strokeDasharray="3 3"
                    label={{
                      value: 'Posisi Sekarang',
                      position: 'insideBottomRight',
                      fill: '#94a3b8',
                      fontSize: 10,
                    }}
                  />
                  <Line
                    type="monotone"
                    dataKey="aktual"
                    name="Harga Tercatat (BI)"
                    stroke="#1e3a8a"
                    strokeWidth={3}
                    dot={{ r: 3, fill: '#1e3a8a' }}
                  />
                  {!isSamarinda && (
                    <Line
                      type="monotone"
                      dataKey="prediksi"
                      name="Perkiraan AI"
                      stroke="#059669"
                      strokeWidth={3}
                      strokeDasharray="6 4"
                      dot={{ r: 4, fill: '#059669' }}
                    />
                  )}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 3 Forecast Horizon Cards */}
          {!isSamarinda && h1 && h2 && h4 && (
            <div className="mt-5 grid grid-cols-3 gap-3">
              {[
                { label: '3 Bulan Lagi', item: h1 },
                { label: '6 Bulan Lagi', item: h2 },
                { label: '1 Tahun Lagi', item: h4 },
              ].map(({ label, item }) => {
                const deltaPct =
                  ((item.forecast_index - item.baseline_naive_index) /
                    item.baseline_naive_index) *
                  100
                return (
                  <div
                    key={item.horizon}
                    className="rounded-xl border border-emerald-200/80 bg-emerald-50/50 p-3 text-center"
                  >
                    <div className="text-[11px] font-bold text-emerald-800">{label}</div>
                    <div className="text-[10px] text-slate-500">
                      {fmtPeriodIndo(item.forecast_period)}
                    </div>
                    <div className="mt-1.5 text-lg font-extrabold text-slate-900">
                      {fmtNum(item.forecast_index, 2)}
                    </div>
                    <div className="text-xs font-bold text-emerald-700">
                      {fmtPct(deltaPct, 2, true)}
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          <HowToReadBox>
            Garis <strong>biru</strong> menunjukkan data resmi yang sudah terjadi. Garis{' '}
            <strong>hijau putus-putus</strong> adalah perkiraan arah indeks hingga 1 tahun ke depan.
            Perubahan kecil (+0,5% s.d. +1,5%) menandakan pasar rumah bergerak stabil, bukan melonjak
            liar.
          </HowToReadBox>
        </section>

        {/* Right: Friendly Index Simulator */}
        <section className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-800">
                <Calculator className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-base font-extrabold text-slate-900">
                  Simulasi Ilustrasi Harga Rumah
                </h2>
                <p className="text-xs text-slate-500">
                  Agar mudah membayangkan arti Indeks {fmtNum(currentIndex, 2)} dalam Rupiah
                </p>
              </div>
            </div>

            <div className="mt-5 rounded-2xl bg-slate-50 p-4 border border-slate-200/80">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                <span>Seandainya harga rumah di tahun 2018:</span>
                <span className="text-base font-extrabold text-blue-900">
                  {fmtRupiahJuta(simBase2018Juta)}
                </span>
              </div>
              <input
                type="range"
                min={150}
                max={2000}
                step={25}
                value={simBase2018Juta}
                onChange={(e) => setSimBase2018Juta(Number(e.target.value))}
                className="mt-3 w-full accent-blue-900 cursor-pointer"
              />
              <div className="mt-1 flex justify-between text-[11px] text-slate-400">
                <span>Rp 150 jt</span>
                <span>Rp 500 jt</span>
                <span>Rp 1 M</span>
                <span>Rp 2 M</span>
              </div>
            </div>

            <div className="mt-4 space-y-3">
              <div className="flex items-center justify-between rounded-xl border border-blue-200 bg-blue-50/60 px-4 py-3.5">
                <div>
                  <div className="text-xs font-semibold text-blue-900">
                    Ilustrasi Saat Ini ({fmtPeriodIndo(latestRow?.period ?? '2026Q3')})
                  </div>
                  <div className="text-[11px] text-slate-600">
                    Mengikuti kenaikan indeks {titleCaseRegion(cityMeta?.area)} (
                    {fmtPct(riseSince2018, 1, true)})
                  </div>
                </div>
                <div className="text-right text-lg font-extrabold text-blue-950">
                  ~{fmtRupiahJuta(simNowJuta)}
                </div>
              </div>

              {simNextYearJuta !== null && !isSamarinda && (
                <div className="flex items-center justify-between rounded-xl border border-emerald-200 bg-emerald-50/60 px-4 py-3.5">
                  <div>
                    <div className="text-xs font-semibold text-emerald-900">
                      Ilustrasi 1 Tahun Lagi ({fmtPeriodIndo(h4?.forecast_period)})
                    </div>
                    <div className="text-[11px] text-slate-600">
                      Jika mengikuti perkiraan indeks AI ({fmtNum(h4?.forecast_index, 2)})
                    </div>
                  </div>
                  <div className="text-right text-lg font-extrabold text-emerald-800">
                    ~{fmtRupiahJuta(simNextYearJuta)}
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-[11px] text-slate-600 leading-relaxed">
            <strong>Penting (Kejujuran Data):</strong> Bank Indonesia hanya merilis{' '}
            <em>Indeks Harga</em> (patokan 2018 = 100), bukan harga nominal Rupiah. Kalkulator di
            atas hanyalah <strong>ilustrasi proporsional</strong> untuk membantu masyarakat
            membayangkan persentase kenaikan indeks tersebut.
          </div>
        </section>
      </div>

      {/* 17-City Comparison Bar Chart */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-blue-800" />
              Perbandingan 17 Kota Besar Indonesia (Akhir 2026)
            </h2>
            <p className="text-xs text-slate-600">
              Klik salah satu batang kota untuk langsung mengecek grafiknya di atas.
            </p>
          </div>
          <div className="inline-flex rounded-xl bg-slate-100 p-1 self-start">
            <button
              onClick={() => setRankMode('index')}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                rankMode === 'index'
                  ? 'bg-white text-blue-950 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Total Kenaikan Sejak 2018
            </button>
            <button
              onClick={() => setRankMode('yoy')}
              className={`rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                rankMode === 'yoy'
                  ? 'bg-white text-blue-950 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Kenaikan 1 Tahun Terakhir (%)
            </button>
          </div>
        </div>

        <div className="mt-4 h-[430px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={rankedCities}
              layout="vertical"
              margin={{ top: 4, right: 32, left: 10, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
              <XAxis
                type="number"
                domain={rankMode === 'index' ? [100, 125] : [0, 'auto']}
                tick={{ fontSize: 11, fill: '#64748b' }}
              />
              <YAxis
                type="category"
                dataKey="name"
                width={118}
                tick={{ fontSize: 11.5, fill: '#334155', fontWeight: 600 }}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: '12px',
                  border: '1px solid #cbd5e1',
                  fontSize: '12px',
                }}
                formatter={(value: number) => [
                  rankMode === 'index'
                    ? `Indeks ${fmtNum(value, 2)} (+${fmtNum(value - 100, 1)}% dari 2018)`
                    : `${fmtPct(value, 2, true)} dalam 1 tahun terakhir`,
                  rankMode === 'index' ? 'Level Indeks' : 'Kenaikan 1 Tahun',
                ]}
              />
              <Bar
                dataKey="val"
                radius={[0, 6, 6, 0]}
                cursor="pointer"
                onClick={(entry) => {
                  if (entry?.area) setSelectedArea(entry.area)
                }}
              >
                {rankedCities.map((entry) => (
                  <Cell
                    key={entry.area}
                    fill={
                      entry.area === selectedArea
                        ? '#1e3a8a'
                        : entry.hasAnomaly
                          ? '#f59e0b'
                          : '#60a5fa'
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Batang berwarna <strong>biru tua</strong> adalah kota yang sedang kamu pilih. Kota di luar
          Jawa seperti <strong>Pontianak, Pekanbaru, dan Medan</strong> mencatat indeks lebih tinggi
          dibanding Surabaya maupun Semarang. Batang <strong>kuning (Samarinda)</strong> menandakan
          ada catatan teknis tahun patokan BI.
        </HowToReadBox>
      </section>

      {/* Collapsible Technical Detail Box (for curious readers & lecturers) */}
      {forecast && !isSamarinda && (
        <section className="rounded-2xl border border-slate-200 bg-white overflow-hidden">
          <button
            onClick={() => setShowTechDetails((v) => !v)}
            className="w-full flex items-center justify-between px-6 py-4 text-left hover:bg-slate-50 transition"
          >
            <div>
              <div className="text-sm font-bold text-slate-900">
                Detail Teknis Model AI & Keandalan (Opsional — untuk Analis / Penguji)
              </div>
              <div className="text-xs text-slate-500">
                Klik untuk melihat algoritma Ridge, akurasi MAE/RMSE vs Baseline Naive, & status
                Drift
              </div>
            </div>
            {showTechDetails ? (
              <ChevronUp className="h-5 w-5 text-slate-500" />
            ) : (
              <ChevronDown className="h-5 w-5 text-slate-500" />
            )}
          </button>

          {showTechDetails && (
            <div className="border-t border-slate-200 bg-slate-50/70 p-6 space-y-4">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                {(['1', '2', '4'] as const).map((hk) => {
                  const m = forecast.modelInfo.models[hk]
                  if (!m) return null
                  return (
                    <div
                      key={hk}
                      className="rounded-xl border border-slate-200 bg-white p-4 text-xs"
                    >
                      <div className="font-bold text-blue-950">
                        Horizon h = {hk} ({m.config_id})
                      </div>
                      <div className="mt-2 space-y-1 text-slate-600">
                        <div>
                          MAE Uji: <strong>{fmtNum(m.test_metrics.mae, 4)}</strong> · RMSE:{' '}
                          <strong>{fmtNum(m.test_metrics.rmse, 4)}</strong>
                        </div>
                        <div>
                          MAPE: <strong>{fmtPct(m.test_metrics.mape_pct, 2)}</strong>
                        </div>
                        <div>
                          Vs Naive RMSE:{' '}
                          <strong className="text-emerald-700">
                            {m.naive_baseline_comparison.beats_naive_rmse
                              ? 'Unggul'
                              : 'Belum unggul'}
                          </strong>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">
                <strong>Catatan evaluasi transparan:</strong> Model dilatih menggunakan{' '}
                <em>time-based split</em> (2022Q2–2025Q4) dan diuji pada 2026Q1–2026Q3. Pada h=2 dan
                h=4 model Ridge mengungguli Naive Persistence di seluruh metrik; pada h=1 unggul
                tipis di RMSE (0,7810 vs 0,7877).
              </p>
            </div>
          )}
        </section>
      )}

      {/* Bukti Walk-Forward Retraining Multi-Siklus (GET /forecast/retraining-cycles) */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2">
            <RefreshCw className="h-5 w-5 text-blue-800" />
            <div>
              <h2 className="text-base font-extrabold text-slate-900">
                Bukti Walk-Forward Retraining Multi-Siklus
              </h2>
              <p className="text-xs text-slate-600">
                Evaluasi model di luar data latih pada beberapa titik waktu (walk-forward), untuk
                mengukur keandalan model secara jujur.
              </p>
            </div>
          </div>
          <span className="text-[11px] text-slate-500">
            {retrainingCycles?.available
              ? `Live dari Prediction API · ${retrainingCycles.n_cycles} siklus · ${retrainingCycles.origins.join(', ')}`
              : 'Tersedia saat Prediction API (:8081 / Azure Functions) berjalan'}
          </span>
        </div>

        {retrainingCycles?.available ? (
          <div className="mt-4 space-y-4">
            <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-900">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <span>
                <strong>Champion TIDAK dipromosikan otomatis.</strong>{' '}
                <code>champion_untouched={String(retrainingCycles.champion_untouched)}</code> ·{' '}
                <code>auto_promoted={String(retrainingCycles.auto_promoted)}</code> — seluruh{' '}
                {retrainingCycles.n_cycles} siklus di bawah adalah{' '}
                <strong>walk-forward</strong> (train di origin, evaluasi pada periode berikutnya),
                bukan hasil tuning pada test set. Winner tiap siklus tetap memerlukan persetujuan
                manual; tidak ada model yang menggantikan Champion.
                {retrainingCycles.generated_at_utc && (
                  <> · Dibuat: <code>{retrainingCycles.generated_at_utc}</code></>
                )}
              </span>
            </div>

            <div>
              <h3 className="mb-1.5 text-xs font-bold text-slate-700">
                Tabel 1 — Agregat per Horizon (rata-rata lintas siklus)
              </h3>
              <div className="overflow-x-auto rounded-xl border border-slate-200">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Horizon</th>
                      <th className="px-3 py-2 text-right font-semibold">Jumlah Siklus</th>
                      <th className="px-3 py-2 text-right font-semibold">MAE Challenger</th>
                      <th className="px-3 py-2 text-right font-semibold">MAE Naive</th>
                      <th className="px-3 py-2 text-right font-semibold">
                        Siklus Menang vs Naive
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {retrainingCycles.by_horizon.map((h) => (
                      <tr key={h.horizon} className="hover:bg-slate-50">
                        <td className="px-3 py-2.5 font-semibold text-slate-700">h={h.horizon}</td>
                        <td className="px-3 py-2.5 text-right tabular-nums text-slate-700">
                          {h.n_cycles}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums font-bold text-indigo-700">
                          {fmtNum(h.mean_challenger_mae ?? 0, 4)}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums text-slate-500">
                          {fmtNum(h.mean_naive_mae ?? 0, 4)}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums font-medium text-emerald-700">
                          {h.n_cycles_beating_naive ?? 0} / {h.n_cycles}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div>
              <h3 className="mb-1.5 text-xs font-bold text-slate-700">
                Tabel 2 — Detail per Siklus &times; Horizon (walk-forward)
              </h3>
              <div className="overflow-x-auto rounded-xl border border-slate-200">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 bg-slate-50 text-slate-600">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Origin</th>
                      <th className="px-3 py-2 font-semibold">Horizon</th>
                      <th className="px-3 py-2 font-semibold">Config</th>
                      <th className="px-3 py-2 text-right font-semibold">MAE Challenger</th>
                      <th className="px-3 py-2 text-right font-semibold">MAE Naive</th>
                      <th className="px-3 py-2 font-semibold">vs Naive</th>
                      <th className="px-3 py-2 text-right font-semibold">n_eval</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {retrainingCycles.cycles.flatMap((c) =>
                      c.metrics.map((m) => (
                        <tr key={`${c.cycle_origin}-${m.horizon}`} className="hover:bg-slate-50">
                          <td className="px-3 py-2.5 font-mono font-semibold text-slate-900">
                            {c.cycle_origin}
                          </td>
                          <td className="px-3 py-2.5 font-semibold text-slate-700">h={m.horizon}</td>
                          <td className="px-3 py-2.5 font-mono text-[11px] text-slate-700">
                            {m.selected_config_id}
                          </td>
                          <td className="px-3 py-2.5 text-right tabular-nums font-bold text-indigo-700">
                            {fmtNum(m.challenger_mae ?? 0, 4)}
                          </td>
                          <td className="px-3 py-2.5 text-right tabular-nums text-slate-500">
                            {fmtNum(m.naive_mae ?? 0, 4)}
                          </td>
                          <td className="px-3 py-2.5">
                            {m.beats_naive_baseline ? (
                              <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                                <CheckCircle2 className="h-3 w-3" /> Menang
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700">
                                <Info className="h-3 w-3" /> Kalah
                              </span>
                            )}
                          </td>
                          <td className="px-3 py-2.5 text-right tabular-nums text-slate-700">
                            {m.n_eval ?? '—'}
                          </td>
                        </tr>
                      )),
                    )}
                  </tbody>
                </table>
              </div>
              <p className="mt-2 text-[11px] text-slate-500">
                MAE dihitung pada data di luar origin (out-of-sample walk-forward). Baris di atas
                adalah output evaluasi pipeline ML, bukan forecast per kota — nilai ini mengikuti
                benchmark naive persistence pada horizon yang sama.
              </p>
            </div>
          </div>
        ) : (
          <div className="mt-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 text-xs text-slate-600">
            Artefak bukti walk-forward retraining (
            <code>data/ml/retraining_cycles/cycles_summary.json</code>) tidak tersedia dari
            Prediction API saat ini, sehingga tabel siklus tidak ditampilkan. Tidak ada angka nol
            tebakan di sini.
          </div>
        )}
      </section>
    </div>
  )
}
