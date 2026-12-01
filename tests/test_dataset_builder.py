"""Unit and integration tests for ml.dataset_builder."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ml.dataset_builder import (
    PANEL_GRAIN,
    TARGET_VINTAGE,
    build_city_context_table,
    build_lag_features,
    build_lag_plus_context_dataset,
    filter_clean_panel,
    run_build,
    validate_datasets,
)


def _make_index_row(
    area: str,
    geo_code: str | None,
    building_type: str,
    period: str,
    vintage: str,
    index_value: float,
    series_type: str = "city",
    join_eligible: bool = True,
    qc_flag: str = "ok",
    match_status: str = "matched",
) -> dict:
    year_s, q_s = period.split("Q")
    return {
        "price_index_key": f"pi_{area}_{building_type}_{period}_{vintage}",
        "source_row_key": f"{area}|{building_type}|{period}|{vintage}",
        "area": area,
        "area_label_variant": None,
        "area_label_source": area,
        "series_type": series_type,
        "geography_level": "regency" if series_type == "city" else series_type,
        "geography_code": geo_code,
        "geography_name": f"Kota {area.title()}" if geo_code else None,
        "geography_match_status": match_status,
        "is_official_code": geo_code is not None,
        "join_eligible": join_eligible,
        "building_type": building_type,
        "building_type_label": building_type,
        "period": period,
        "year": int(year_s),
        "quarter": int(q_s),
        "vintage": vintage,
        "index_value": float(index_value),
        "base_year": 2018,
        "index_type": "IHPR_Primer",
        "market_segment": "primer",
        "index_constructor": "Bank Indonesia",
        "qc_flag": qc_flag,
        "qc_note": "",
        "decision_status": "approved_contract_A",
    }


def _make_growth_row(
    area: str,
    geo_code: str | None,
    building_type: str,
    period: str,
    vintage: str,
    growth_type: str,
    growth_value_pct: float,
    series_type: str = "city",
    join_eligible: bool = True,
    anomaly_flag: str = "none",
    is_forecasting_eligible: bool = True,
    qc_flag: str = "ok",
) -> dict:
    year_s, q_s = period.split("Q")
    return {
        "area": area,
        "geography_code": geo_code,
        "building_type": building_type,
        "period": period,
        "year": int(year_s),
        "quarter": int(q_s),
        "vintage": vintage,
        "growth_type": growth_type,
        "growth_value_pct": float(growth_value_pct),
        "series_type": series_type,
        "join_eligible": join_eligible,
        "anomaly_flag": anomaly_flag,
        "is_forecasting_eligible": is_forecasting_eligible,
        "qc_flag": qc_flag,
    }


class TestDatasetBuilder(unittest.TestCase):
    def test_vintage_eligibility_qc_and_samarinda_filters(self) -> None:
        idx_rows = [
            # Valid 2026Q3 city rows
            _make_index_row("BANDUNG", "3273", "TOTAL", "2022Q2", "2026Q3", 105.0),
            _make_index_row("BANDUNG", "3273", "TOTAL", "2022Q3", "2026Q3", 106.0),
            # Older vintage (must be excluded)
            _make_index_row("BANDUNG", "3273", "TOTAL", "2022Q2", "2025Q3", 104.9),
            # Multi-city aggregate & national (must be excluded)
            _make_index_row(
                "GABUNGAN 18 KOTA", None, "TOTAL", "2022Q2", "2026Q3", 108.0,
                series_type="multi_city_aggregate", join_eligible=False, match_status="non_geographic_aggregate",
            ),
            _make_index_row(
                "NASIONAL", "99", "TOTAL", "2022Q2", "2026Q3", 107.0,
                series_type="national", join_eligible=True, match_status="matched",
            ),
            # Carried forward row (must be excluded)
            _make_index_row(
                "BANDUNG", "3273", "TOTAL", "2022Q4", "2026Q3", 106.0,
                qc_flag="carried_forward",
            ),
            # Unmatched geography status (must be excluded)
            _make_index_row(
                "BANDUNG", "3273", "TOTAL", "2023Q1", "2026Q3", 107.5,
                match_status="ambiguous_multi_region",
            ),
            # Samarinda row marked qc_flag=ok in index, but anomaly in growth table (must be excluded)
            _make_index_row("SAMARINDA", "6472", "TOTAL", "2022Q3", "2026Q3", 105.27),
            _make_index_row("SAMARINDA", "6472", "TOTAL", "2022Q4", "2026Q3", 105.80),
        ]
        growth_rows = [
            _make_growth_row("BANDUNG", "3273", "TOTAL", "2022Q2", "2026Q3", "qoq", 0.5),
            _make_growth_row("BANDUNG", "3273", "TOTAL", "2022Q3", "2026Q3", "qoq", 0.95),
            _make_growth_row(
                "SAMARINDA", "6472", "TOTAL", "2022Q3", "2026Q3", "qoq", 0.27,
                anomaly_flag="anomaly_rebase_2002_2018", is_forecasting_eligible=False,
                qc_flag="anomaly_rebase_2002_2018",
            ),
            _make_growth_row("SAMARINDA", "6472", "TOTAL", "2022Q4", "2026Q3", "qoq", 0.50),
        ]
        clean, meta = filter_clean_panel(pd.DataFrame(idx_rows), pd.DataFrame(growth_rows))

        self.assertEqual(len(clean), 3)
        self.assertEqual(set(clean["vintage"]), {TARGET_VINTAGE})
        self.assertEqual(set(clean["series_type"]), {"city"})
        self.assertEqual(set(clean["qc_flag"]), {"ok"})
        self.assertEqual(set(clean["geography_match_status"]), {"matched"})
        self.assertTrue(bool(clean["join_eligible"].all()))
        # Samarinda 2022Q3 excluded while 2022Q4 retained
        sam = clean[clean["area"] == "SAMARINDA"]
        self.assertEqual(list(sam["period"]), ["2022Q4"])
        self.assertEqual(len(meta["excluded_index_rows"]), 1)

    def test_exact_calendar_lags_and_rolling_respect_gaps(self) -> None:
        # Quarters 2022Q2, 2022Q3, [gap at 2022Q4], 2023Q1, 2023Q2, 2023Q3
        periods_vals = [
            ("2022Q2", 100.0),
            ("2022Q3", 102.0),
            ("2023Q1", 105.0),
            ("2023Q2", 107.1),
            ("2023Q3", 109.242),
        ]
        idx_df = pd.DataFrame([
            _make_index_row("SURABAYA", "3578", "TOTAL", p, "2026Q3", v)
            for p, v in periods_vals
        ])
        growth_df = pd.DataFrame([
            _make_growth_row("SURABAYA", "3578", "TOTAL", p, "2026Q3", "qoq", 1.0)
            for p, _ in periods_vals
        ] + [
            _make_growth_row("SURABAYA", "3578", "TOTAL", p, "2026Q3", "yoy", 2.0)
            for p, _ in periods_vals
        ])
        clean, _ = filter_clean_panel(idx_df, growth_df)
        feat = build_lag_features(clean, growth_df).set_index("period")

        # At 2023Q1, 2022Q4 was missing -> lag_1 MUST be NaN (not 102.0!), lag_2 MUST be 102.0
        self.assertTrue(pd.isna(feat.loc["2023Q1", "index_lag_1"]))
        self.assertAlmostEqual(float(feat.loc["2023Q1", "index_lag_2"]), 102.0)

        # At 2023Q2, lag_1=105.0, lag_4=100.0 (2022Q2)
        self.assertAlmostEqual(float(feat.loc["2023Q2", "index_lag_1"]), 105.0)
        self.assertAlmostEqual(float(feat.loc["2023Q2", "index_lag_4"]), 100.0)
        self.assertAlmostEqual(float(feat.loc["2023Q2", "qoq_computed_pct"]), 2.0)
        self.assertAlmostEqual(float(feat.loc["2023Q2", "yoy_computed_pct"]), 7.1)

        # At 2022Q3, target_h1=NaN because 2022Q4 is missing; target_h2=105.0 (2023Q1)
        self.assertTrue(pd.isna(feat.loc["2022Q3", "target_index_h1"]))
        self.assertAlmostEqual(float(feat.loc["2022Q3", "target_index_h2"]), 105.0)

        # Rolling mean at 2023Q3 uses valid QoQ values in [2022Q4(NaN), 2023Q1(NaN), 2023Q2(2.0), 2023Q3(2.0)]
        self.assertAlmostEqual(float(feat.loc["2023Q3", "rolling_mean_qoq_4q"]), 2.0, places=5)
        # Last quarter must have NULL horizon targets (never imputed)
        self.assertTrue(pd.isna(feat.loc["2023Q3", "target_index_h1"]))
        self.assertTrue(pd.isna(feat.loc["2023Q3", "target_index_h2"]))
        self.assertTrue(pd.isna(feat.loc["2023Q3", "target_index_h4"]))

    def test_no_future_leakage_under_future_perturbation(self) -> None:
        quarters = ["2022Q2", "2022Q3", "2022Q4", "2023Q1", "2023Q2", "2023Q3"]
        vals_a = [100.0, 101.0, 102.0, 103.0, 104.0, 105.0]
        vals_b = [100.0, 101.0, 102.0, 103.0, 999.0, 1500.0]

        def _build_from_vals(vals: list[float]) -> pd.DataFrame:
            idx_df = pd.DataFrame([
                _make_index_row("MEDAN", "1275", "KECIL", p, "2026Q3", v)
                for p, v in zip(quarters, vals)
            ])
            growth_df = pd.DataFrame([
                _make_growth_row("MEDAN", "1275", "KECIL", p, "2026Q3", "qoq", 1.0)
                for p in quarters
            ])
            clean, _ = filter_clean_panel(idx_df, growth_df)
            return build_lag_features(clean, growth_df).set_index("period")

        feat_a = _build_from_vals(vals_a)
        feat_b = _build_from_vals(vals_b)

        causal_cols = [
            "index_lag_1", "index_lag_2", "index_lag_4",
            "qoq_computed_pct", "yoy_computed_pct", "rolling_mean_qoq_4q",
        ]
        early_periods = ["2022Q2", "2022Q3", "2022Q4", "2023Q1"]
        pd.testing.assert_frame_equal(
            feat_a.loc[early_periods, causal_cols],
            feat_b.loc[early_periods, causal_cols],
        )

    def test_grain_uniqueness_and_city_context_no_fanout(self) -> None:
        idx_df = pd.DataFrame([
            _make_index_row("BANDUNG", "3273", "TOTAL", "2025Q4", "2026Q3", 110.0),
            _make_index_row("BANDUNG", "3273", "TOTAL", "2026Q1", "2026Q3", 111.0),
        ])
        growth_df = pd.DataFrame([
            _make_growth_row("BANDUNG", "3273", "TOTAL", "2025Q4", "2026Q3", "qoq", 0.5),
            _make_growth_row("BANDUNG", "3273", "TOTAL", "2026Q1", "2026Q3", "qoq", 0.9),
        ])
        clean, _ = filter_clean_panel(idx_df, growth_df)
        lag_df = build_lag_features(clean, growth_df)
        self.assertEqual(int(lag_df.duplicated(subset=PANEL_GRAIN).sum()), 0)

        backlog = pd.DataFrame([
            {"geography_code": "3273", "join_eligible": True, "backlog_type": "backlog_1", "observation_year": 2026, "backlog_pct": 18.0},
            {"geography_code": "3273", "join_eligible": True, "backlog_type": "backlog_2", "observation_year": 2026, "backlog_pct": 12.0},
        ])
        condition = pd.DataFrame([
            {"geography_code": "3273", "join_eligible": True, "indicator_code": "hunian_layak", "observation_year": 2025, "value": 70.0},
        ])
        socio = pd.DataFrame([
            {"geography_code": "3273", "join_eligible": True, "indicator_code": "pengeluaran_per_kapita", "observation_year": 2026, "value": 20038.0},
        ])
        supply = pd.DataFrame([
            {"regency_code": "3273", "join_eligible": True, "supply_project_latest_key": "s1", "is_stale": False, "tipe_rumah": "tapak"},
            {"regency_code": "3273", "join_eligible": True, "supply_project_latest_key": "s2", "is_stale": True, "tipe_rumah": "susun"},
        ])
        ctx_tbl = build_city_context_table(["3273"], backlog, condition, socio, supply)
        merged = build_lag_plus_context_dataset(lag_df, ctx_tbl).set_index("period")

        self.assertEqual(len(merged), len(lag_df))
        self.assertIn("ctx_backlog_1_pct_2026", merged.columns)
        self.assertIn("ctx_backlog_2_pct_2026", merged.columns)
        self.assertTrue(bool(merged.loc["2025Q4", "ctx_is_future_snapshot_for_row"]))
        self.assertFalse(bool(merged.loc["2026Q1", "ctx_is_future_snapshot_for_row"]))

    def test_integration_real_gold_parquet(self) -> None:
        gold_dir = Path("data/gold/parquet")
        if not (gold_dir / "gold_price_index.parquet").exists():
            self.skipTest("Real Gold Parquet files not present")

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            report = run_build(gold_dir, out_dir)
            self.assertTrue(report["all_checks_passed"], msg=f"Checks failed: {report['checks']}")
            self.assertTrue((out_dir / "panel_clean.parquet").exists())
            self.assertTrue((out_dir / "features_lag_only.parquet").exists())
            self.assertTrue((out_dir / "features_lag_plus_city_context.parquet").exists())
            self.assertTrue((out_dir / "dataset_validation_report.json").exists())
            self.assertTrue((out_dir / "dataset_summary.md").exists())


if __name__ == "__main__":
    unittest.main()
