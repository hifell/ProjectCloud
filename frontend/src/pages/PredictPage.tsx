import { useEffect, useMemo, useState } from 'react'
import {
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Info,
  RefreshCw,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import type {
  BuildingType,
  DashboardBundle,
  ForecastHorizon,
  MultiHorizonForecastBundle,
  PriceIndexRow,
} from '../types/housing'
import { fetchMultiHorizonForecast, fetchPriceIndexSeries, getApiConfigInfo } from '../services/api'
import { fmtNum, fmtPct } from '../utils/format'

interface PredictPageProps {
  bundle: DashboardBundle
  goldOnline: boolean
  predictOnline: boolean
}

export function PredictPage({ bundle, goldOnline, predictOnline }: PredictPageProps) {
  const cities = bundle.indicators.market_intelligence.city_indicators_2026Q3
    .slice()
    .sort((a, b) => a.area.localeCompare(b.area))

  const [geoCode, setGeoCode] = useState<string>('3273')
  const [buildingType, setBuildingType] = useState<BuildingType>('TOTAL')
  const [focusHorizon, setFocusHorizon] = useState<ForecastHorizon>(4)
  const [historical, setHistorical] = useState<PriceIndexRow[]>([])
  const [forecastBundle, setForecastBundle] = useState<MultiHorizonForecastBundle | null>(null)
  const [loading, setLoading] = useState<boolean>(true)

  const apiInfo = getApiConfigInfo()
  const selectedCity = cities.find((c) => c.geography_code === geoCode) ?? cities[0]

  useEffect(() => {
    if (!selectedCity) return
    let active = true
    setLoading(true)
    fetchPriceIndexSeries({
      area: selectedCity.area,
      buildingType,
      vintage: '2026Q3',
      goldOnline,
      bundle,
    })
      .then((histRes) => {
        if (!active) return null
        setHistorical(histRes.rows)
        return fetchMultiHorizonForecast({
          geographyCode: selectedCity.geography_code,
          area: selectedCity.area,
          geographyName: selectedCity.geography_name,
          buildingType,
          predictOnline,
          historicalRows: histRes.rows,
        })
      })
      .then((res) => {
        if (!active || !res) return
        setForecastBundle(res)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [selectedCity, buildingType, goldOnline, predictOnline, bundle])

  const activeForecasts = useMemo(() => {
    if (!forecastBundle) return []
    return forecastBundle.forecasts.filter((f) => f.horizon <= focusHorizon)
  }, [forecastBundle, focusHorizon])

  const focusForecast = activeForecasts[activeForecasts.length - 1]
  const sourceOriginPeriod = focusForecast?.source_period ?? '2026Q3'
  const retrainingCycles = forecastBundle?.retrainingCycles ?? null

  const chartData = useMemo(() => {
    const histMap = new Map(historical.map((r) => [r.period, r.index_value]))
    const originVal = histMap.get(sourceOriginPeriod) ?? historical[historical.length - 1]?.index_value

    const histPoints = historical.map((r) => ({
      period: r.period,
      actual: r.index_value,
      predicted: r.period === sourceOriginPeriod ? r.index_value : null,
      naive: r.period === sourceOriginPeriod ? r.index_value : null,
    }))

    const predPoints = activeForecasts.map((f) => ({
      period: f.forecast_period,
      actual: null,
      predicted: f.forecast_index,
      naive: f.baseline_naive_index ?? originVal ?? null,
    }))

    return [...histPoints, ...predPoints]
  }, [historical, activeForecasts, sourceOriginPeriod])

  return (
    <div className="space-y-6">
      {/* Connection Status Banner */}
      <div
        className={`rounded-2xl p-4 border flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs ${
          forecastBundle?.mode === 'live'
            ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
            : 'bg-indigo-50 border-indigo-200 text-indigo-900'
        }`}
      >
        <div className="flex items-start gap-2.5">
          <Cpu className="w-4 h-4 shrink-0 mt-0.5" />
          <div>
            <div className="font-bold">
              {forecastBundle?.mode === 'live'
                ? 'Terhubung Live ke IHPR Prediction API (Anggota 3 · FastAPI / Azure Functions)'
                : 'Mode Pratinjau Kontrak — 100% Sinkron Skema prediction_api Anggota 3'}
            </div>
            <p className="mt-0.5 opacity-90">
              Base URL: <code>{apiInfo.predictApiBase}</code> · Endpoint:{' '}
              <code>POST /forecast/predict</code>, <code>GET /forecast/model-info</code>,{' '}
              <code>GET /forecast/monitoring</code>,{' '}
              <code>GET /forecast/retraining-cycles</code> · Target:{' '}
              <strong>Indeks IHPR (2018=100), bukan Rupiah</strong>.
            </p>
          </div>
        </div>
        <span className="inline-flex items-center px-2.5 py-1 rounded-full font-semibold bg-white/85 border border-current/15 shrink-0">
          {forecastBundle?.mode === 'live' ? 'LIVE ML API' : 'CONTRACT PREVIEW'}
        </span>
      </div>

      {/* Controls */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">
              Kota (`geography_code` resmi BPS · 17 Kota BI)
            </label>
            <select
              value={geoCode}
              onChange={(e) => setGeoCode(e.target.value)}
              className="w-full text-sm font-semibold bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
            >
              {cities.map((c) => (
                <option key={c.geography_code} value={c.geography_code}>
                  {c.area} — {c.geography_name} ({c.geography_code})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">
              Tipe Bangunan (`building_type`)
            </label>
            <select
              value={buildingType}
              onChange={(e) => setBuildingType(e.target.value as BuildingType)}
              className="w-full text-sm font-medium bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-slate-900"
            >
              <option value="TOTAL">TOTAL (Gabungan Semua Tipe)</option>
              <option value="KECIL">KECIL (Rumah Sederhana)</option>
              <option value="MENENGAH">MENENGAH</option>
              <option value="BESAR">BESAR</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">
              Horizon Tampilan (`horizon`: 1, 2, 4)
            </label>
            <div className="grid grid-cols-3 gap-1.5 bg-slate-100 p-1 rounded-xl">
              {([1, 2, 4] as ForecastHorizon[]).map((h) => (
                <button
                  key={h}
                  onClick={() => setFocusHorizon(h)}
                  className={`py-1.5 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                    focusHorizon === h
                      ? 'bg-white text-indigo-700 shadow-xs'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  s.d. h={h}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Special Origin / Samarinda Warnings */}
        <div className="mt-4 space-y-2">
          {focusForecast?.is_stale_origin && (
            <div className="flex items-start gap-2 text-xs bg-amber-50 border border-amber-200 text-amber-900 rounded-xl px-3.5 py-2">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <span>
                <strong>Stale Origin (`is_stale_origin=true`):</strong> observasi seri bersih
                terakhir (<code>qc_flag=ok</code>) untuk seri ini adalah{' '}
                <strong>{focusForecast.source_period}</strong> (lebih lama dari periode dataset{' '}
                {focusForecast.latest_dataset_period} karena baris terbaru berstatus{' '}
                <code>carried_forward</code>).
              </span>
            </div>
          )}
          {selectedCity?.area === 'SAMARINDA' && (
            <div className="flex items-start gap-2 text-xs bg-rose-50 border border-rose-200 text-rose-900 rounded-xl px-3.5 py-2">
              <ShieldAlert className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
              <span>
                <strong>Catatan Samarinda:</strong> 16 baris anomali rebase 2002→2018 (
                <code>is_forecasting_eligible=false</code>) dikecualikan dari pipeline training
                model Anggota 3.
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Main Forecast Chart */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <span>
                Historis &amp; Proyeksi IHPR — {selectedCity?.area} ({buildingType})
              </span>
            </h2>
            <p className="text-xs text-slate-500">
              Origin observasi bersih: <strong>{sourceOriginPeriod}</strong> · Membandingkan{' '}
              <strong>Champion Model (Ridge)</strong> vs{' '}
              <strong>Baseline Naive Persistence</strong> · Indeks (2018=100)
            </p>
          </div>
          {focusForecast && (
            <div className="text-right">
              <div className="text-[11px] text-slate-500">
                Forecast h={focusForecast.horizon} ({focusForecast.forecast_period})
              </div>
              <div className="text-xl font-bold text-indigo-700 tabular-nums">
                {fmtNum(focusForecast.forecast_index, 2)}
              </div>
            </div>
          )}
        </div>

        {loading ? (
          <div className="h-[310px] flex items-center justify-center text-sm text-slate-400">
            Memuat historis &amp; memanggil POST /forecast/predict...
          </div>
        ) : (
          <div className="h-[310px]">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData} margin={{ top: 14, right: 20, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="period" tick={{ fontSize: 11, fill: '#64748b' }} tickLine={false} />
                <YAxis
                  domain={['auto', 'auto']}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                  width={48}
                />
                <ReferenceLine
                  x={sourceOriginPeriod}
                  stroke="#64748b"
                  strokeDasharray="4 4"
                  label={{
                    value: `Origin (${sourceOriginPeriod})`,
                    position: 'top',
                    fontSize: 10,
                    fill: '#475569',
                  }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: 'none',
                    borderRadius: '12px',
                    color: '#f8fafc',
                    fontSize: '12px',
                  }}
                  formatter={(val: number, name: string) => [
                    `${fmtNum(val, 2)} (2018=100)`,
                    name === 'actual'
                      ? 'Aktual (BI)'
                      : name === 'predicted'
                        ? 'Forecast Model Champion'
                        : 'Baseline Naive Persistence',
                  ]}
                />
                <Line
                  type="monotone"
                  dataKey="actual"
                  stroke="#0f172a"
                  strokeWidth={2.5}
                  dot={{ r: 3, fill: '#0f172a' }}
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="naive"
                  stroke="#94a3b8"
                  strokeWidth={1.8}
                  strokeDasharray="3 3"
                  dot={{ r: 3, fill: '#94a3b8' }}
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="predicted"
                  stroke="#4f46e5"
                  strokeWidth={2.5}
                  strokeDasharray="6 4"
                  dot={{ r: 5, fill: '#4f46e5', stroke: '#fff', strokeWidth: 2 }}
                  connectNulls={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}

        {focusForecast && (
          <div className="mt-3 p-3 rounded-xl bg-slate-50 border border-slate-200/80 text-[11px] text-slate-600 leading-relaxed">
            <strong className="text-slate-800">Disclaimer Resmi Model:</strong>{' '}
            {focusForecast.disclaimer}
          </div>
        )}
      </div>

      {/* Multi-Horizon Results Table + Champion Model Evaluation */}
      {forecastBundle && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {/* Output per Horizon */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              Output Prediksi Multi-Horizon (`POST /forecast/predict`)
            </h3>
            <p className="text-xs text-slate-500 mb-3">
              `geography_code={forecastBundle.geography_code}` · `building_type=
              {forecastBundle.building_type}`
            </p>
            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-3 py-2 font-semibold">Horizon</th>
                    <th className="px-3 py-2 font-semibold">Target</th>
                    <th className="px-3 py-2 font-semibold text-right">Forecast</th>
                    <th className="px-3 py-2 font-semibold text-right">Naive</th>
                    <th className="px-3 py-2 font-semibold text-right">Delta vs Naive</th>
                    <th className="px-3 py-2 font-semibold">Model</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {forecastBundle.forecasts.map((f) => {
                    const delta = f.forecast_index - f.baseline_naive_index
                    const deltaPct = (delta / f.baseline_naive_index) * 100
                    return (
                      <tr key={f.horizon} className="hover:bg-slate-50">
                        <td className="px-3 py-2.5 font-semibold text-slate-700">h={f.horizon}</td>
                        <td className="px-3 py-2.5 font-mono font-semibold text-slate-900">
                          {f.forecast_period}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums font-bold text-indigo-700">
                          {fmtNum(f.forecast_index, 4)}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums text-slate-500">
                          {fmtNum(f.baseline_naive_index, 2)}
                        </td>
                        <td className="px-3 py-2.5 text-right tabular-nums text-emerald-700 font-medium">
                          {fmtPct(deltaPct, 2, true)}
                        </td>
                        <td className="px-3 py-2.5 font-mono text-[11px] text-slate-700">
                          {f.model_name}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Model Info (GET /forecast/model-info) */}
          <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs space-y-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Evaluasi Champion Model vs Naive (`GET /forecast/model-info`)
              </h3>
              <p className="text-xs text-slate-500">
                Seleksi: <code>{forecastBundle.modelInfo.selection_method}</code> · Status:{' '}
                <code>{forecastBundle.modelInfo.decision_status}</code>
              </p>
            </div>

            <div className="overflow-x-auto border border-slate-200 rounded-xl">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-3 py-2 font-semibold">Horizon</th>
                    <th className="px-3 py-2 font-semibold">Champion</th>
                    <th className="px-3 py-2 font-semibold text-right">Test MAE</th>
                    <th className="px-3 py-2 font-semibold text-right">Test RMSE</th>
                    <th className="px-3 py-2 font-semibold">vs Naive</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(['1', '2', '4'] as const).map((hKey) => {
                    const m = forecastBundle.modelInfo.models[hKey]
                    if (!m) return null
                    const beatsMae = m.naive_baseline_comparison.beats_naive_mae
                    const beatsRmse = m.naive_baseline_comparison.beats_naive_rmse
                    return (
                      <tr key={hKey} className="hover:bg-slate-50">
                        <td className="px-3 py-2 font-semibold">h={m.horizon}</td>
                        <td className="px-3 py-2 font-mono text-[11px] text-slate-800">
                          {m.config_id}
                        </td>
                        <td className="px-3 py-2 text-right tabular-nums font-semibold">
                          {fmtNum(m.test_metrics.mae, 4)}
                        </td>
                        <td className="px-3 py-2 text-right tabular-nums text-slate-700">
                          {fmtNum(m.test_metrics.rmse, 4)}
                        </td>
                        <td className="px-3 py-2">
                          {beatsMae ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold">
                              <CheckCircle2 className="w-3 h-3" /> Unggul MAE &amp; RMSE
                            </span>
                          ) : beatsRmse ? (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-semibold">
                              <Info className="w-3 h-3" /> Unggul RMSE saja
                            </span>
                          ) : (
                            <span className="text-[11px] text-slate-500">—</span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>

            <ul className="space-y-1 text-[11px] text-slate-600 list-disc pl-4">
              {forecastBundle.modelInfo.evaluation_notes.map((n, i) => (
                <li key={i}>{n}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {/* Monitoring & Drift Status (GET /forecast/monitoring) */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex items-center justify-between gap-2 mb-3">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-indigo-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Pemantauan Drift &amp; Status Retraining (`GET /forecast/monitoring`)
            </h3>
          </div>
          <span className="text-[11px] text-slate-500">
            {forecastBundle?.monitoring
              ? 'Live dari Prediction API Anggota 3'
              : 'Aktif otomatis saat Prediction API (:8081 / Azure Functions) berjalan'}
          </span>
        </div>

        {forecastBundle?.monitoring ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="rounded-xl border border-slate-200 p-3.5 bg-slate-50">
              <div className="text-[11px] uppercase font-bold text-slate-500">Feature Drift</div>
              <div className="text-base font-bold text-slate-900 mt-1">
                {forecastBundle.monitoring.actual_observations.feature_drift.overall_status ?? '—'}
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Observasi aktual (terpisah dari simulasi terkontrol)
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 p-3.5 bg-slate-50">
              <div className="text-[11px] uppercase font-bold text-slate-500">
                Performance Monitoring
              </div>
              <div className="text-base font-bold text-slate-900 mt-1">
                {forecastBundle.monitoring.actual_observations.performance_monitoring
                  .overall_status ?? '—'}
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                {forecastBundle.monitoring.actual_observations.performance_monitoring
                  .post_test_actuals_note ?? 'Memantau metrik pasca-evaluasi test'}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 p-3.5 bg-slate-50">
              <div className="text-[11px] uppercase font-bold text-slate-500">
                Rekomendasi Retraining
              </div>
              <div className="text-base font-bold text-slate-900 mt-1">
                {forecastBundle.monitoring.actual_observations.vintage_and_retraining
                  .latest_retraining_recommendation?.recommendation ?? '—'}
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                {forecastBundle.monitoring.actual_observations.vintage_and_retraining
                  .latest_retraining_recommendation?.reason ??
                  'Promosi model memerlukan persetujuan manual.'}
              </p>
            </div>
          </div>
        ) : (
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 text-xs text-slate-600">
            Jalankan layanan prediksi Anggota 3 (<code>python -m prediction_api.app --port 8081</code>{' '}
            atau set <code>VITE_PREDICT_API_URL</code> ke URL Azure Functions Anggota 3) untuk
            menampilkan status aktual <strong>Feature Drift</strong>,{' '}
            <strong>Performance Monitoring</strong>, dan{' '}
            <strong>Rekomendasi Retraining</strong> secara live.
          </div>
        )}
      </div>

      {/* Multi-Siklus Walk-Forward Retraining (GET /forecast/retraining-cycles) */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
          <div className="flex items-center gap-2">
            <RefreshCw className="w-4 h-4 text-indigo-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Bukti Walk-Forward Retraining Multi-Siklus (`GET /forecast/retraining-cycles`)
            </h3>
          </div>
          <span className="text-[11px] text-slate-500">
            {retrainingCycles?.available
              ? `Live dari Prediction API · ${retrainingCycles.n_cycles} siklus · ${retrainingCycles.origins.join(', ')}`
              : 'Tersedia saat Prediction API (:8081 / Azure Functions) berjalan'}
          </span>
        </div>

        {retrainingCycles?.available ? (
          <div className="space-y-4">
            {/* Catatan eksplisit: Champion tidak dipromosikan otomatis */}
            <div className="flex items-start gap-2 text-xs bg-emerald-50 border border-emerald-200 text-emerald-900 rounded-xl px-3.5 py-2">
              <ShieldAlert className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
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

            {/* Tabel 1: agregat per horizon */}
            <div>
              <h4 className="text-xs font-bold text-slate-700 mb-1.5">
                Tabel 1 — Agregat per Horizon (rata-rata lintas siklus)
              </h4>
              <div className="overflow-x-auto border border-slate-200 rounded-xl">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Horizon</th>
                      <th className="px-3 py-2 font-semibold text-right">Jumlah Siklus</th>
                      <th className="px-3 py-2 font-semibold text-right">MAE Challenger</th>
                      <th className="px-3 py-2 font-semibold text-right">MAE Naive</th>
                      <th className="px-3 py-2 font-semibold text-right">Siklus Menang vs Naive</th>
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

            {/* Tabel 2: detail per siklus x horizon */}
            <div>
              <h4 className="text-xs font-bold text-slate-700 mb-1.5">
                Tabel 2 — Detail per Siklus &times; Horizon (walk-forward)
              </h4>
              <div className="overflow-x-auto border border-slate-200 rounded-xl">
                <table className="w-full text-xs text-left">
                  <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                    <tr>
                      <th className="px-3 py-2 font-semibold">Origin</th>
                      <th className="px-3 py-2 font-semibold">Horizon</th>
                      <th className="px-3 py-2 font-semibold">Config</th>
                      <th className="px-3 py-2 font-semibold text-right">MAE Challenger</th>
                      <th className="px-3 py-2 font-semibold text-right">MAE Naive</th>
                      <th className="px-3 py-2 font-semibold">vs Naive</th>
                      <th className="px-3 py-2 font-semibold text-right">n_eval</th>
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
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold">
                                <CheckCircle2 className="w-3 h-3" /> Menang
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-semibold">
                                <Info className="w-3 h-3" /> Kalah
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
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 text-xs text-slate-600">
            {forecastBundle?.mode === 'live' ? (
              <>
                Artefak bukti walk-forward retraining (<code>data/ml/retraining_cycles/cycles_summary.json</code>)
                tidak tersedia di Prediction API saat ini, sehingga tabel siklus tidak ditampilkan.
                Tidak ada angka nol tebakan di sini.
              </>
            ) : (
              <>
                Jalankan layanan prediksi Anggota 3 (<code>python -m prediction_api.app --port 8081</code>{' '}
                atau set <code>VITE_PREDICT_API_URL</code> ke URL Azure Functions Anggota 3) untuk
                menampilkan tabel bukti walk-forward retraining multi-siklus secara live.
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
