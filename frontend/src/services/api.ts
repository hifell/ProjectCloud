import type {
  BuildingType,
  DashboardBundle,
  ForecastHorizon,
  GrowthType,
  ModelInfoApiResponse,
  MonitoringApiResponse,
  MultiHorizonForecastBundle,
  PredictApiResponse,
  PredictHealthResponse,
  PriceGrowthRow,
  PriceIndexRow,
  RetrainingCyclesApiResponse,
  SupplyProjectRow,
  Vintage,
} from '../types/housing'
import { nextQuarters } from '../utils/format'

const DATA_API_BASE = (import.meta.env.VITE_DATA_API_URL || '/api-gold').replace(/\/$/, '')
const PREDICT_API_BASE = (import.meta.env.VITE_PREDICT_API_URL || '/api-predict').replace(/\/$/, '')

let cachedBundle: DashboardBundle | null = null

async function fetchJsonWithTimeout<T>(
  url: string,
  options?: RequestInit,
  timeoutMs = 4500,
): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetch(url, { ...options, signal: controller.signal })
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`)
    }
    return (await res.json()) as T
  } finally {
    clearTimeout(timer)
  }
}

export async function loadDashboardBundle(): Promise<DashboardBundle> {
  if (cachedBundle) return cachedBundle
  const res = await fetch('/data/dashboard_aggregates.json')
  if (!res.ok) {
    throw new Error('Gagal memuat snapshot agregat Gold (/data/dashboard_aggregates.json)')
  }
  cachedBundle = (await res.json()) as DashboardBundle
  return cachedBundle
}

export async function checkGoldApiHealth(): Promise<{ online: boolean; service?: string }> {
  try {
    const data = await fetchJsonWithTimeout<{ status: string; service: string }>(
      `${DATA_API_BASE}/health`,
      undefined,
      2500,
    )
    return { online: data.status === 'ok', service: data.service }
  } catch {
    return { online: false }
  }
}

export async function checkPredictApiHealth(): Promise<{
  online: boolean
  health?: PredictHealthResponse
}> {
  if (!PREDICT_API_BASE) return { online: false }
  try {
    const data = await fetchJsonWithTimeout<PredictHealthResponse>(
      `${PREDICT_API_BASE}/health`,
      undefined,
      2500,
    )
    return { online: data.status === 'ok', health: data }
  } catch {
    return { online: false }
  }
}

export async function fetchPriceIndexSeries(params: {
  area: string
  buildingType: BuildingType
  vintage: Vintage
  goldOnline: boolean
  bundle: DashboardBundle
}): Promise<{ rows: PriceIndexRow[]; source: 'live_api' | 'gold_snapshot' }> {
  const { area, buildingType, vintage, goldOnline, bundle } = params
  if (goldOnline) {
    try {
      const qs = new URLSearchParams({
        area,
        building_type: buildingType,
        vintage,
        limit: '100',
      })
      const data = await fetchJsonWithTimeout<{ rows: PriceIndexRow[] }>(
        `${DATA_API_BASE}/price-index?${qs.toString()}`,
      )
      const sorted = [...data.rows].sort((a, b) => a.period.localeCompare(b.period))
      return { rows: sorted, source: 'live_api' }
    } catch {
      // fallback below
    }
  }
  const rows = bundle.fallback.price_index
    .filter((r) => r.area === area && r.building_type === buildingType && r.vintage === vintage)
    .sort((a, b) => a.period.localeCompare(b.period))
  return { rows, source: 'gold_snapshot' }
}

export async function fetchPriceGrowthSeries(params: {
  area: string
  buildingType: BuildingType
  vintage: Vintage
  growthType: GrowthType
  goldOnline: boolean
  bundle: DashboardBundle
}): Promise<{ rows: PriceGrowthRow[]; source: 'live_api' | 'gold_snapshot' }> {
  const { area, buildingType, vintage, growthType, goldOnline, bundle } = params
  if (goldOnline) {
    try {
      const qs = new URLSearchParams({
        area,
        building_type: buildingType,
        vintage,
        growth_type: growthType,
        limit: '100',
      })
      const data = await fetchJsonWithTimeout<{ rows: PriceGrowthRow[] }>(
        `${DATA_API_BASE}/price-growth?${qs.toString()}`,
      )
      const sorted = [...data.rows].sort((a, b) => a.period.localeCompare(b.period))
      return { rows: sorted, source: 'live_api' }
    } catch {
      // fallback below
    }
  }
  const rows = bundle.fallback.price_growth
    .filter(
      (r) =>
        r.area === area &&
        r.building_type === buildingType &&
        r.vintage === vintage &&
        r.growth_type === growthType,
    )
    .sort((a, b) => a.period.localeCompare(b.period))
  return { rows, source: 'gold_snapshot' }
}

export async function fetchSupplyProjectsDrilldown(params: {
  provinceCode: string
  tipeRumah: string
  goldOnline: boolean
  bundle: DashboardBundle
}): Promise<{ rows: SupplyProjectRow[]; totalMatched: number; source: 'live_api' | 'gold_snapshot' }> {
  const { provinceCode, tipeRumah, goldOnline, bundle } = params
  // Mitigasi QA Tahap 3: pada gold_supply_project_latest, Kep. Riau (21) tercatat province_code=14.
  const queryProvCode = provinceCode === '21' ? '14' : provinceCode

  if (goldOnline) {
    try {
      const qs = new URLSearchParams({ limit: '500' })
      if (queryProvCode && queryProvCode !== 'ALL') qs.set('province_code', queryProvCode)
      if (tipeRumah && tipeRumah !== 'ALL') qs.set('tipe_rumah', tipeRumah)
      const data = await fetchJsonWithTimeout<{ count: number; rows: SupplyProjectRow[] }>(
        `${DATA_API_BASE}/supply?${qs.toString()}`,
        undefined,
        5000,
      )
      let rows = data.rows
      if (provinceCode === '21') {
        rows = rows.filter((r) => (r.regency_code || '').startsWith('21'))
      } else if (provinceCode === '14') {
        rows = rows.filter((r) => (r.regency_code || '').startsWith('14'))
      }
      return {
        rows: rows.slice(0, 120),
        totalMatched: provinceCode === '21' || provinceCode === '14' ? rows.length : data.count,
        source: 'live_api',
      }
    } catch {
      // fallback below
    }
  }

  let rows = bundle.supply.sample_projects
  if (provinceCode && provinceCode !== 'ALL') {
    rows = rows.filter((r) => r.province_code === provinceCode)
  }
  if (tipeRumah && tipeRumah !== 'ALL') {
    rows = rows.filter((r) => r.tipe_rumah === tipeRumah)
  }
  return { rows: rows.slice(0, 120), totalMatched: rows.length, source: 'gold_snapshot' }
}

// === Integrasi Kontrak Nyata Anggota 3 (prediction_api / azure_prediction_api) ===

const REGISTRY_PREVIEW_MODEL_INFO: ModelInfoApiResponse = {
  service: 'ihpr-prediction-api',
  target_vintage: '2026Q3',
  index_base: '2018=100',
  selection_method: 'expanding_window_cv_train_only',
  decision_status: 'provisional_pending_D4',
  models: {
    '1': {
      horizon: 1,
      algorithm: 'Ridge',
      config_id: 'Ridge_a1',
      feature_experiment: 'exp2_compact_broad',
      target_formulation: 'direct_level',
      params: { alpha: 1.0 },
      selection_method: 'expanding_window_cv_train_only',
      cv_metrics: { n_folds: 4, mean_mae: 0.4248, mean_rmse: 0.6364 },
      test_metrics: { n_eval: 126, mae: 0.4966, rmse: 0.781, mape_pct: 0.4367 },
      naive_baseline_comparison: {
        naive_mae: 0.4652,
        naive_rmse: 0.7877,
        beats_naive_mae: false,
        beats_naive_rmse: true,
      },
      train_period_range: ['2022Q2', '2025Q4'],
      test_period_range: ['2026Q1', '2026Q3'],
      vintage: '2026Q3',
    },
    '2': {
      horizon: 2,
      algorithm: 'Ridge',
      config_id: 'Ridge_a10',
      feature_experiment: 'exp2_compact_broad',
      target_formulation: 'direct_level',
      params: { alpha: 10.0 },
      selection_method: 'expanding_window_cv_train_only',
      cv_metrics: { n_folds: 4, mean_mae: 0.6505, mean_rmse: 0.9048 },
      test_metrics: { n_eval: 119, mae: 0.7408, rmse: 1.0735, mape_pct: 0.6469 },
      naive_baseline_comparison: {
        beats_naive_mae: true,
        beats_naive_rmse: true,
      },
      train_period_range: ['2022Q2', '2025Q4'],
      test_period_range: ['2026Q1', '2026Q3'],
      vintage: '2026Q3',
    },
    '4': {
      horizon: 4,
      algorithm: 'Ridge',
      config_id: 'Ridge_a10',
      feature_experiment: 'exp2_compact_broad',
      target_formulation: 'direct_level',
      params: { alpha: 10.0 },
      selection_method: 'expanding_window_cv_train_only',
      cv_metrics: { n_folds: 4, mean_mae: 0.8093, mean_rmse: 1.0628 },
      test_metrics: { n_eval: 116, mae: 0.9829, rmse: 1.3581, mape_pct: 0.858 },
      naive_baseline_comparison: {
        beats_naive_mae: true,
        beats_naive_rmse: true,
      },
      train_period_range: ['2022Q2', '2025Q4'],
      test_period_range: ['2026Q1', '2026Q3'],
      vintage: '2026Q3',
    },
  },
  evaluation_notes: [
    'Output model adalah indeks IHPR (basis 2018=100), bukan nominal harga rumah dalam Rupiah.',
    'Pada h=1 (Ridge_a1), model kalah tipis dari Naive Persistence pada MAE (0.4966 vs 0.4652) dan unggul tipis pada RMSE (0.7810 vs 0.7877).',
    'Pada h=2 dan h=4 (Ridge_a10), model mengungguli Naive Persistence pada MAE, RMSE, dan MAPE.',
    'Fitur bi_qoq_pct dan bi_yoy_pct berasal dari gold_price_growth yang berstatus provisional_pending_D4.',
  ],
}

export async function fetchRetrainingCycles(): Promise<RetrainingCyclesApiResponse | null> {
  if (!PREDICT_API_BASE) return null
  try {
    return await fetchJsonWithTimeout<RetrainingCyclesApiResponse>(
      `${PREDICT_API_BASE}/forecast/retraining-cycles`,
      undefined,
      6000,
    )
  } catch {
    // Prediction API tidak terjangkau / endpoint tidak tersedia.
    return null
  }
}

export async function fetchMultiHorizonForecast(params: {
  geographyCode: string
  area: string
  geographyName: string
  buildingType: BuildingType
  predictOnline: boolean
  historicalRows: PriceIndexRow[]
}): Promise<MultiHorizonForecastBundle> {
  const { geographyCode, area, geographyName, buildingType, predictOnline, historicalRows } = params
  const horizons: ForecastHorizon[] = [1, 2, 4]

  if (predictOnline && PREDICT_API_BASE) {
    try {
      const [forecasts, modelInfo, monitoring, retrainingCycles] = await Promise.all([
        Promise.all(
          horizons.map((h) =>
            fetchJsonWithTimeout<PredictApiResponse>(
              `${PREDICT_API_BASE}/forecast/predict`,
              {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                  geography_code: geographyCode,
                  building_type: buildingType,
                  horizon: h,
                }),
              },
              6000,
            ),
          ),
        ),
        fetchJsonWithTimeout<ModelInfoApiResponse>(`${PREDICT_API_BASE}/forecast/model-info`),
        fetchJsonWithTimeout<MonitoringApiResponse>(`${PREDICT_API_BASE}/forecast/monitoring`).catch(
          () => null,
        ),
        fetchRetrainingCycles(),
      ])

      return {
        mode: 'live',
        geography_code: geographyCode,
        area,
        geography_name: geographyName,
        building_type: buildingType,
        forecasts,
        modelInfo,
        monitoring,
        retrainingCycles,
      }
    } catch {
      // Fallback to contract preview below
    }
  }

  // Fallback Pratinjau Kontrak (identik 1:1 dengan skema prediction_api/schemas.py Anggota 3)
  const sorted = [...historicalRows].sort((a, b) => a.period.localeCompare(b.period))
  const cleanObs = sorted.filter((r) => r.qc_flag === 'ok')
  const originRow = cleanObs[cleanObs.length - 1] ?? sorted[sorted.length - 1]
  const latestDatasetPeriod = sorted[sorted.length - 1]?.period ?? '2026Q3'
  const sourcePeriod = originRow?.period ?? '2026Q3'
  const baseVal = originRow?.index_value ?? 110.0
  const isStaleOrigin = sourcePeriod < latestDatasetPeriod

  const prev4 = sorted[Math.max(0, sorted.length - 5)]
  const recentStepPct =
    originRow && prev4 && sorted.length >= 5
      ? Math.max(-0.15, Math.min(0.8, ((originRow.index_value / prev4.index_value) ** 0.25 - 1) * 100))
      : 0.22

  const future4 = nextQuarters(sourcePeriod, 4)
  const forecasts: PredictApiResponse[] = horizons.map((h) => {
    const forecastPeriod = future4[h - 1] ?? sourcePeriod
    const projected = Number((baseVal * (1 + (recentStepPct / 100) * h)).toFixed(4))
    const modelName = h === 1 ? 'Ridge_a1' : 'Ridge_a10'
    return {
      geography_code: geographyCode,
      geography_name: geographyName,
      area,
      building_type: buildingType,
      horizon: h,
      forecast_index: projected,
      index_base: '2018=100',
      unit: 'IHPR index points (base 2018=100, not IDR)',
      forecast_period: forecastPeriod,
      source_period: sourcePeriod,
      latest_dataset_period: latestDatasetPeriod,
      is_stale_origin: isStaleOrigin,
      has_imputed_rolling_feature: false,
      vintage: '2026Q3',
      model_version: `h${h}__exp2_compact_broad__direct_level__${modelName}`,
      model_name: modelName,
      baseline_naive_index: baseVal,
      decision_status: 'provisional_pending_D4',
      provenance: `Sumber: Bank Indonesia, Survei Harga Properti Residensial (SHPR), dataset vintage 2026Q3 (observasi seri bersih terakhir: ${sourcePeriod})`,
      disclaimer:
        'Mode Pratinjau Kontrak (server prediction_api Anggota 3 belum berjalan di branch ini). Output asli berasal dari POST /forecast/predict dengan satuan Indeks IHPR (2018=100), bukan Rupiah.',
    }
  })

  return {
    mode: 'contract_preview',
    geography_code: geographyCode,
    area,
    geography_name: geographyName,
    building_type: buildingType,
    forecasts,
    modelInfo: REGISTRY_PREVIEW_MODEL_INFO,
    monitoring: null,
    retrainingCycles: null,
  }
}

export function getApiConfigInfo() {
  return {
    dataApiBase: DATA_API_BASE,
    predictApiBase: PREDICT_API_BASE,
  }
}
