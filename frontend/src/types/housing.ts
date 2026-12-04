export type TabId = 'overview' | 'market' | 'policy' | 'supply' | 'predict'

export type Vintage = '2026Q3' | '2025Q3'
export type BuildingType = 'TOTAL' | 'KECIL' | 'MENENGAH' | 'BESAR'
export type GrowthType = 'yoy' | 'qoq'
export type BacklogType = 'backlog_1' | 'backlog_2'
export type BacklogUnit = 'pct' | 'households'

export interface PriceIndexRow {
  area: string
  series_type: 'city' | 'national' | 'multi_city_aggregate'
  geography_code: string | null
  geography_name: string | null
  building_type: BuildingType
  period: string
  year: number
  quarter: number
  vintage: Vintage
  index_value: number
  qc_flag: string
}

export interface PriceGrowthRow {
  area: string
  series_type: 'city' | 'multi_city_aggregate'
  geography_code: string | null
  building_type: BuildingType
  period: string
  vintage: Vintage
  growth_type: GrowthType
  growth_value_pct: number
  anomaly_flag: string
  anomaly_detail: string | null
  is_forecasting_eligible: boolean
  qc_flag: string
}

export interface CityIndicatorRow {
  area: string
  geography_code: string
  geography_name: string
  index_2026Q3_total: number
  index_2022Q2_total: number
  cum_change_2022Q2_2026Q3_pct: number
  yoy_2026Q3_pct: number
  qoq_2026Q3_pct: number
  avg_yoy_4q_pct: number
  yoy_4q_ago_pct: number | null
  yoy_accel_vs_4q_avg_pp: number
  qoq_volatility_std_pp: number
  index_2026Q3_kecil: number
  index_2026Q3_menengah: number
  index_2026Q3_besar: number
  spread_kecil_minus_besar_idx: number
  latest_qc_flag: string
  carried_forward_rows_all_types: number
  carried_forward_share_pct: number
  has_source_anomaly: boolean
  momentum_regime: string
}

export interface ProvincePolicyRow {
  geography_code: string
  geography_name: string
  b1_pct_2026: number
  b1_hh_k_2026: number
  b2_pct_2026: number
  b2_hh_k_2026: number
  hunian_layak_pct_2025: number
  exp_per_capita_k_2026: number
  supply_projects_recorded: number
  supply_fresh_projects: number
  supply_developers: number
  supply_latest_state_as_of: string
  supply_fresh_share_pct: number
  policy_quadrant:
    | 'Q1_Tekanan_Ganda'
    | 'Q2_Tekanan_Kepemilikan_Urban'
    | 'Q3_Tekanan_Kualitas_Hunian'
    | 'Q4_Relatif_Terkendali'
}

export interface BacklogNationalRow {
  observation_year: number
  backlog_type: BacklogType
  backlog_pct: number
  backlog_households_thousand: number
}

export interface BacklogProvinceRow {
  geography_code: string
  geography_name: string
  observation_year: number
  backlog_type: BacklogType
  backlog_pct: number
  backlog_households_thousand: number
}

export interface BacklogRegencyRow {
  geography_code: string | null
  geography_name: string
  backlog_type: BacklogType
  backlog_pct: number | null
  backlog_households_thousand: number | null
  is_source_value_missing: boolean
  qc_flag: string
}

export interface ConditionRow {
  geography_level?: string
  geography_code: string | null
  geography_name: string
  indicator_code: string
  value: number
}

export interface SocioProvinceRow {
  geography_level: string
  geography_code: string | null
  geography_name: string
  panel_id: string
  indicator_code: string
  indicator_subcategory: string
  observation_year: number
  value: number
  unit: string
}

export interface SupplyProvinceAgg {
  province_code: string
  province_name: string
  projects: number
  fresh_projects: number
  stale_projects: number
  tapak: number
  susun: number
  developers: number
  earliest_state_as_of: string
  latest_state_as_of: string
  fresh_share_pct: number
}

export interface SupplyProjectRow {
  perumahan: string
  pengembang: string
  asosiasi: string | null
  province_code: string
  provinsi: string
  regency_code: string | null
  kabupaten: string
  kecamatan: string
  tipe_rumah: string
  state_as_of: string
  age_months: number
  is_stale: boolean
}

export interface GovernanceExceptionRow {
  source_table: string
  exception_type: string
  raw_region_name: string
  source_vintage: string
  affected_row_count: number
  exception_reason: string
}

export interface DashboardBundle {
  generated_from: string
  indicators: {
    market_intelligence: {
      national_index_reference: {
        vintage: string
        latest_period: string
        index_2026Q3_total: number
        index_2022Q2_total: number
        derived_cum_change_2022Q2_2026Q3_pct: number
        derived_index_yoy_pct: number
        derived_index_qoq_pct: number
      }
      city_momentum_regime_distribution: Record<string, number>
      city_indicators_2026Q3: CityIndicatorRow[]
    }
    policy_quadrants_38_provinces: {
      thresholds_median_38_provinces: {
        backlog_1_median_pct: number
        backlog_2_median_pct: number
      }
      quadrant_summary: Record<string, { count: number; provinces: string[] }>
      province_policy_table: ProvincePolicyRow[]
    }
  }
  supply: {
    summary: {
      total_projects_recorded: number
      unique_developers: number
      provinces_covered: number
      regencies_covered: number
      regency_code_null_rows: number
      fresh_projects: number
      stale_projects: number
      fresh_share_pct: number
      tapak_projects: number
      susun_projects: number
      tapak_share_pct: number
      state_as_of_min: string
      state_as_of_max: string
      duplicate_grain_rows: number
    }
    by_province: SupplyProvinceAgg[]
    top20_regencies: Array<{
      regency_code: string
      kabupaten: string
      province_name: string
      projects: number
      fresh_projects: number
      developers: number
      latest_state_as_of: string
    }>
    by_state_year: Array<{
      state_year: number
      projects: number
      fresh_projects: number
      stale_projects: number
    }>
    by_asosiasi: Array<{ asosiasi: string; projects: number }>
    top15_developers: Array<{
      pengembang: string
      projects: number
      fresh_projects: number
      provinces: number
      latest_state_as_of: string
    }>
    sample_projects: SupplyProjectRow[]
  }
  fallback: {
    price_index: PriceIndexRow[]
    price_growth: PriceGrowthRow[]
    backlog_national: BacklogNationalRow[]
    backlog_province: BacklogProvinceRow[]
    backlog_regency_2026: BacklogRegencyRow[]
    condition_province: ConditionRow[]
    condition_regency: ConditionRow[]
    socio_province: SocioProvinceRow[]
  }
  governance: {
    validation_summary: { passed: number; warnings: number; failed: number; skipped: number }
    tables: Array<{ table: string; rows: number; decision_status: string; source: string }>
    exceptions: GovernanceExceptionRow[]
  }
}

// === Kontrak Asli Anggota 3 (prediction_api/schemas.py) ===

export type ForecastHorizon = 1 | 2 | 4

export interface PredictHealthResponse {
  status: string
  service: string
  models_loaded: Record<string, boolean>
  features_available: boolean
  valid_cities_count: number
  errors: string[]
}

export interface PredictApiResponse {
  geography_code: string
  geography_name: string
  area: string
  building_type: BuildingType
  horizon: ForecastHorizon
  forecast_index: number
  index_base: string
  unit: string
  forecast_period: string
  source_period: string
  latest_dataset_period: string
  is_stale_origin: boolean
  has_imputed_rolling_feature: boolean
  vintage: string
  model_version: string
  model_name: string
  baseline_naive_index: number
  decision_status: string
  provenance: string
  disclaimer: string
}

export interface ModelHorizonInfo {
  horizon: number
  algorithm: string
  config_id: string
  feature_experiment: string
  target_formulation: string
  params: Record<string, unknown>
  selection_method: string
  cv_metrics: {
    n_folds?: number
    mean_mae?: number
    mean_rmse?: number
    naive_mean_mae?: number
    naive_mean_rmse?: number
  }
  test_metrics: {
    n_eval?: number
    mae?: number
    rmse?: number
    mape_pct?: number
  }
  naive_baseline_comparison: {
    naive_mae?: number
    naive_rmse?: number
    naive_mape_pct?: number
    beats_naive_mae?: boolean | null
    beats_naive_rmse?: boolean | null
  }
  train_period_range: string[]
  test_period_range: string[]
  vintage: string
}

export interface ModelInfoApiResponse {
  service: string
  target_vintage: string
  index_base: string
  selection_method: string
  decision_status: string
  models: Record<string, ModelHorizonInfo>
  evaluation_notes: string[]
}

export interface MonitoringApiResponse {
  service: string
  actual_observations: {
    feature_drift: {
      generated_at_utc?: string
      baseline_definition?: string
      current_window_definition?: string
      overall_status?: string
    }
    performance_monitoring: {
      generated_at_utc?: string
      overall_status?: string
      post_test_actuals_note?: string
      horizons?: Record<
        string,
        {
          model_key?: string
          status?: string
          latest_observed_period?: string
        }
      >
    }
    vintage_and_retraining: {
      retraining_eligibility?: Record<string, unknown>
      governance_status?: Record<string, unknown>
      champion_status?: {
        target_vintage?: string
        created_at_utc?: string
        models?: Record<string, string>
        champion_untouched?: boolean
      }
      latest_retraining_recommendation?: {
        recommendation?: string
        reason?: string
        auto_promoted?: boolean
        promotion_requires_manual_approval?: boolean
      }
    }
  }
  simulations_and_dry_runs: {
    warning?: string
    controlled_drift_simulations?: unknown
    retraining_dry_run?: {
      is_verification_dry_run?: boolean
      candidate_id?: string
      executed_challenger_training?: boolean
    } | null
  }
}

export interface RetrainingCycleMetric {
  horizon: number
  selected_config_id: string
  challenger_mae: number | null
  naive_mae: number | null
  beats_naive_baseline: boolean | null
  n_eval: number | null
}

export interface RetrainingCycle {
  cycle_origin: string
  n_horizons_evaluated: number
  metrics: RetrainingCycleMetric[]
}

export interface RetrainingHorizonAggregate {
  horizon: number
  n_cycles: number
  mean_challenger_mae: number | null
  mean_naive_mae: number | null
  n_cycles_beating_naive: number | null
}

export interface RetrainingCyclesApiResponse {
  available: boolean
  generated_at_utc: string | null
  n_cycles: number
  origins: string[]
  champion_untouched: boolean | null
  auto_promoted: boolean | null
  by_horizon: RetrainingHorizonAggregate[]
  cycles: RetrainingCycle[]
}

export interface MultiHorizonForecastBundle {
  mode: 'live' | 'contract_preview'
  geography_code: string
  area: string
  geography_name: string
  building_type: BuildingType
  forecasts: PredictApiResponse[]
  modelInfo: ModelInfoApiResponse
  monitoring: MonitoringApiResponse | null
  retrainingCycles: RetrainingCyclesApiResponse | null
}
