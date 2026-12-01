"""Generator 5 Visualisasi EDA Tahap 2 (300 DPI) untuk Laporan Bab 4 Anggota 2.

Membaca langsung dari `data/gold/parquet/*.parquet` dengan kepatuhan penuh pada
aturan kontrak data `docs/anggota_2_data_handoff.md`:
1. fig1_indeks_nasional_per_tipe.png
   Tren Indeks Harga Properti Primer NASIONAL (2019Q1-2026Q3, basis 2018=100)
   untuk TOTAL, KECIL, MENENGAH, dan BESAR (vintage 2026Q3).
2. fig2_peringkat_17_kota_2026q3.png
   Peringkat 17 Kota BI pada 2026Q3 (Level Indeks 2018=100 di kiri & YoY % di kanan),
   dengan penanda khusus kota carried_forward tinggi & anomali Samarinda (!).
3. fig3_korelasi_sosioekonomi_vs_backlog.png
   Scatter Plot 2 Panel (38 Provinsi): Pengeluaran per Kapita (2026) vs
   Backlog 1 (r = +0,614) & Backlog 2 (r = -0,491) dengan label outlier utama.
4. fig4_backlog2_persen_vs_volume.png
   Dual Horizontal Bar Chart Top 10 Provinsi Backlog 2 (2026):
   Persentase (%) vs Volume Absolut (Ribu Rumah Tangga).
5. fig5_supply_tapera_state_year_stale.png
   Stacked Bar Chart Distribusi Proyek Tapera berdasarkan tahun state_as_of
   (2020-2026) yang diwarnai menurut status Segar (<=12 bln) vs Stale (>12 bln).

Keluaran: `docs/anggota_2/figures/*.png`
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PARQUET = ROOT / "data" / "gold" / "parquet"
OUT_DIR = ROOT / "docs" / "anggota_2" / "figures"

# Global styling untuk kualitas laporan akademik/profesional
plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.7,
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Segoe UI"],
        "text.color": "#0F172A",
        "axes.labelcolor": "#334155",
        "xtick.color": "#475569",
        "ytick.color": "#334155",
    }
)


def fmt_id(val: float, dec: int = 2) -> str:
    s = f"{val:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_int_id(val: int | float) -> str:
    return f"{int(round(val)):,}".replace(",", ".")


def style_axes(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(False)
    ax.grid(axis=grid_axis, color="#E2E8F0", linestyle="--", linewidth=0.75)
    ax.set_axisbelow(True)


def fig1_indeks_nasional() -> Path:
    idx = pd.read_parquet(PARQUET / "gold_price_index.parquet")
    nat = idx[(idx["area"] == "NASIONAL") & (idx["vintage"] == "2026Q3")].copy()
    periods = sorted(nat["period"].unique())
    x_pos = np.arange(len(periods))
    p_map = {p: i for i, p in enumerate(periods)}

    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    style_axes(ax, grid_axis="y")

    styles = {
        "MENENGAH": {"color": "#059669", "lw": 2.3, "ls": "-", "label": "Rumah Menengah (MENENGAH)"},
        "KECIL": {"color": "#2563EB", "lw": 2.3, "ls": "--", "label": "Rumah Kecil/Sederhana (KECIL)"},
        "TOTAL": {"color": "#0F172A", "lw": 3.0, "ls": "-", "label": "Gabungan Semua Tipe (TOTAL)"},
        "BESAR": {"color": "#D97706", "lw": 2.3, "ls": "-.", "label": "Rumah Besar (BESAR)"},
    }

    end_vals: dict[str, tuple[float, float]] = {}
    for btype in ["MENENGAH", "KECIL", "TOTAL", "BESAR"]:
        sub = nat[nat["building_type"] == btype].copy()
        sub["x"] = sub["period"].map(p_map)
        sub = sub.sort_values("x")
        st = styles[btype]
        ax.plot(
            sub["x"],
            sub["index_value"],
            color=st["color"],
            linewidth=st["lw"],
            linestyle=st["ls"],
            label=st["label"],
            marker="o",
            markersize=3.3 if btype == "TOTAL" else 2.5,
            zorder=4 if btype == "TOTAL" else 3,
        )
        end_vals[btype] = (float(sub.iloc[0]["index_value"]), float(sub.iloc[-1]["index_value"]))

    # Anotasi nilai akhir di kanan garis dengan jarak vertikal aman agar tidak bertumpuk
    offsets = {
        "MENENGAH": +0.42,
        "KECIL": -0.48,
        "TOTAL": 0.0,
        "BESAR": 0.0,
    }
    last_x = len(periods) - 1
    for btype in ["MENENGAH", "KECIL", "TOTAL", "BESAR"]:
        first_v, last_v = end_vals[btype]
        chg = (last_v / first_v - 1.0) * 100.0
        txt = f"{btype}: {fmt_id(last_v, 2)} (+{fmt_id(chg, 2)}%)"
        ax.annotate(
            txt,
            xy=(last_x, last_v),
            xytext=(last_x + 0.65, last_v + offsets[btype]),
            fontsize=9.0,
            fontweight="bold" if btype == "TOTAL" else "semibold",
            color=styles[btype]["color"],
            va="center",
            arrowprops=dict(arrowstyle="-", color=styles[btype]["color"], lw=0.8, alpha=0.65),
        )

    # Anotasi titik awal TOTAL
    tot_first = end_vals["TOTAL"][0]
    ax.annotate(
        f"2019Q1 TOTAL\n{fmt_id(tot_first, 2)}",
        xy=(0, tot_first),
        xytext=(1.2, 99.7),
        fontsize=8.5,
        color="#334155",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#F8FAFC", edgecolor="#CBD5E1"),
        arrowprops=dict(arrowstyle="->", color="#64748B", lw=0.9),
    )

    # Highlight kotak temuan utama
    ax.text(
        0.02,
        0.95,
        "Temuan Utama:\n"
        "• Indeks TOTAL naik konsisten +9,99% (100,94 → 111,02)\n"
        "• Segmen KECIL (114,14) & MENENGAH (114,15) naik\n"
        "  jauh lebih cepat dibanding BESAR (108,50)",
        transform=ax.transAxes,
        fontsize=8.8,
        va="top",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#F8FAFC", edgecolor="#CBD5E1", alpha=0.95),
    )

    tick_idx = [i for i, p in enumerate(periods) if (p.endswith("Q1") and p != "2026Q1") or i == len(periods) - 1]
    ax.set_xticks(tick_idx)
    ax.set_xticklabels([periods[i] for i in tick_idx], fontsize=9)
    ax.set_xlim(-0.5, len(periods) + 7.5)
    ax.set_ylim(98.8, 116.2)
    ax.set_ylabel("Indeks Harga Properti Primer (Basis 2018 = 100)", fontsize=10, fontweight="bold")
    ax.set_xlabel("Periode (Triwulan)", fontsize=10, fontweight="bold")

    fig.text(
        0.072,
        0.952,
        "Tren Indeks Harga Properti Primer Nasional menurut Tipe Bangunan (2019Q1–2026Q3)",
        fontsize=12.8,
        fontweight="bold",
        color="#0F172A",
    )
    fig.text(
        0.072,
        0.912,
        "Seri NASIONAL · Vintage 2026Q3 · Satuan: Poin Indeks (2018 = 100), bukan harga nominal Rupiah",
        fontsize=9.2,
        color="#475569",
    )
    ax.legend(
        loc="lower right",
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
        fontsize=8.8,
    )
    fig.text(
        0.072,
        0.015,
        "Sumber: Bank Indonesia — Survei Harga Properti Residensial (SHPR / IHPR Primer), tabel gold_price_index (vintage 2026Q3).",
        fontsize=8,
        color="#64748B",
    )

    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.895])
    out = OUT_DIR / "fig1_indeks_nasional_per_tipe.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def fig2_peringkat_17_kota() -> Path:
    idx = pd.read_parquet(PARQUET / "gold_price_index.parquet")
    gro = pd.read_parquet(PARQUET / "gold_price_growth.parquet")

    idx26 = idx[(idx["vintage"] == "2026Q3") & (idx["series_type"] == "city")].copy()
    nat_latest = float(
        idx[
            (idx["vintage"] == "2026Q3")
            & (idx["area"] == "NASIONAL")
            & (idx["building_type"] == "TOTAL")
            & (idx["period"] == "2026Q3")
        ]["index_value"].iloc[0]
    )

    # Share carried_forward seluruh 4 tipe per kota
    cf_share = (
        idx26.groupby("area")["qc_flag"]
        .apply(lambda s: (s == "carried_forward").mean() * 100.0)
        .rename("cf_share_pct")
    )

    latest_idx = idx26[(idx26["building_type"] == "TOTAL") & (idx26["period"] == "2026Q3")][
        ["area", "index_value", "qc_flag"]
    ].rename(columns={"qc_flag": "latest_idx_qc"})

    latest_yoy = gro[
        (gro["vintage"] == "2026Q3")
        & (gro["series_type"] == "city")
        & (gro["building_type"] == "TOTAL")
        & (gro["period"] == "2026Q3")
        & (gro["growth_type"] == "yoy")
    ][["area", "growth_value_pct", "qc_flag"]].rename(columns={"qc_flag": "latest_yoy_qc"})

    has_anom = (
        gro[(gro["vintage"] == "2026Q3") & (gro["series_type"] == "city")]
        .groupby("area")["anomaly_flag"]
        .apply(lambda s: (s != "none").any())
        .rename("has_anomaly")
    )

    df = (
        latest_idx.merge(latest_yoy, on="area")
        .merge(cf_share, on="area")
        .merge(has_anom, on="area")
    )

    # Flag kualitas untuk pewarnaan
    def tag_area(row) -> tuple[str, str]:
        label = row["area"]
        if row["has_anomaly"]:
            return f"{label} [!] (Anomali + CF 50%)", "#E11D48"
        if row["cf_share_pct"] >= 35 or row["latest_idx_qc"] == "carried_forward":
            return f"{label} * (CF {fmt_id(row['cf_share_pct'], 0)}%)", "#D97706"
        return label, "#4F46E5"

    # Panel kiri urut berdasarkan Indeks; Panel kanan urut berdasarkan YoY
    df_idx = df.sort_values("index_value", ascending=True).reset_index(drop=True)
    df_yoy = df.sort_values("growth_value_pct", ascending=True).reset_index(drop=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 7.6))

    # --- Panel Kiri: Level Indeks 2026Q3 ---
    style_axes(ax1, grid_axis="x")
    labels_1, colors_1 = zip(*[tag_area(r) for _, r in df_idx.iterrows()])
    y1 = np.arange(len(df_idx))
    ax1.barh(y1, df_idx["index_value"], color=colors_1, height=0.68, alpha=0.9)
    ax1.axvline(nat_latest, color="#0F172A", linestyle="--", linewidth=1.3, zorder=5)
    ax1.text(
        nat_latest + 0.25,
        0.55,
        f"Nasional\n({fmt_id(nat_latest, 2)})",
        fontsize=8.3,
        fontweight="bold",
        color="#0F172A",
        va="bottom",
    )
    for i, val in enumerate(df_idx["index_value"]):
        ax1.text(
            val + 0.22,
            i,
            fmt_id(val, 2),
            va="center",
            fontsize=8.3,
            fontweight="bold",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.6, alpha=0.88),
            zorder=6,
        )

    ax1.set_yticks(y1)
    ax1.set_yticklabels(labels_1, fontsize=8.6)
    ax1.set_xlim(100, 125.5)
    ax1.set_xlabel("Indeks Harga Properti Primer (Basis 2018 = 100)", fontsize=9.5, fontweight="semibold")
    ax1.set_title("A. Level Indeks 17 Kota (2026Q3 · TOTAL)", fontsize=10.8, fontweight="bold", loc="left", pad=8)

    # --- Panel Kanan: Pertumbuhan YoY 2026Q3 ---
    style_axes(ax2, grid_axis="x")
    labels_2 = []
    colors_2 = []
    for _, r in df_yoy.iterrows():
        lbl, _ = tag_area(r)
        labels_2.append(lbl)
        if r["has_anomaly"]:
            colors_2.append("#E11D48")
        elif r["growth_value_pct"] < 0:
            colors_2.append("#9F1239")
        elif r["cf_share_pct"] >= 35 or r["latest_idx_qc"] == "carried_forward":
            colors_2.append("#D97706")
        else:
            colors_2.append("#059669")

    y2 = np.arange(len(df_yoy))
    ax2.barh(y2, df_yoy["growth_value_pct"], color=colors_2, height=0.68, alpha=0.9)
    ax2.axvline(0, color="#334155", linewidth=1.0)
    for i, val in enumerate(df_yoy["growth_value_pct"]):
        if val >= 0:
            ax2.text(val + 0.07, i, f"+{fmt_id(val, 2)}%", va="center", fontsize=8.3, fontweight="semibold")
        else:
            ax2.text(val - 0.07, i, f"{fmt_id(val, 2)}%", va="center", ha="right", fontsize=8.3, fontweight="semibold", color="#9F1239")

    ax2.set_yticks(y2)
    ax2.set_yticklabels(labels_2, fontsize=8.6)
    ax2.set_xlim(-0.65, 4.35)
    ax2.set_xlabel("Pertumbuhan Tahunan YoY (%)", fontsize=9.5, fontweight="semibold")
    ax2.set_title("B. Pertumbuhan Harga YoY 17 Kota (2026Q3 · TOTAL)", fontsize=10.8, fontweight="bold", loc="left", pad=8)

    # Legenda penanda kualitas di bagian atas
    from matplotlib.patches import Patch

    legend_handles = [
        Patch(facecolor="#4F46E5", label="Kota Normal (Indeks)"),
        Patch(facecolor="#059669", label="Kota Normal (YoY Positif)"),
        Patch(facecolor="#D97706", label="* Carried Forward Tinggi (≥35% seri / 2026Q3 CF)"),
        Patch(facecolor="#E11D48", label="[!] Samarinda: Anomali Rebase 2002→2018 & CF 50%"),
        Patch(facecolor="#9F1239", label="Kontraksi YoY (< 0%)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.915),
        ncol=3,
        frameon=True,
        facecolor="#F8FAFC",
        edgecolor="#CBD5E1",
        fontsize=8.3,
    )

    fig.suptitle(
        "Peringkat 17 Kota Cakupan BI pada 2026Q3: Kota Luar Jawa Memimpin Level Indeks & Pertumbuhan YoY",
        fontsize=13,
        fontweight="bold",
        y=0.975,
    )
    fig.text(
        0.015,
        0.012,
        "Sumber: Bank Indonesia SHPR (gold_price_index & gold_price_growth, vintage 2026Q3, tipe TOTAL). "
        "Catatan: Indeks tidak additive (tidak dirata-ratakan antar kota); agregat multi-kota dipisahkan.",
        fontsize=8,
        color="#64748B",
    )

    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.855])
    out = OUT_DIR / "fig2_peringkat_17_kota_2026q3.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def fig3_sosioekonomi_vs_backlog() -> Path:
    bl = pd.read_parquet(PARQUET / "gold_housing_backlog.parquet")
    so = pd.read_parquet(PARQUET / "gold_socioeconomic.parquet")

    exp = so[
        (so["indicator_code"] == "pengeluaran_per_kapita")
        & (so["geography_level"] == "province")
        & (~so["is_national_aggregate"])
    ][["geography_code", "geography_name", "value"]].rename(columns={"value": "exp_2026"})

    b1 = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_1")
    ][["geography_code", "geography_name", "backlog_pct"]].rename(
        columns={"backlog_pct": "b1_2026", "geography_name": "prov_label"}
    )

    b2 = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_2")
    ][["geography_code", "backlog_pct"]].rename(columns={"backlog_pct": "b2_2026"})

    df = exp.merge(b1, on="geography_code").merge(b2, on="geography_code")
    assert len(df) == 38

    r1 = float(df["exp_2026"].corr(df["b1_2026"]))
    r2 = float(df["exp_2026"].corr(df["b2_2026"]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 6.2))

    # --- Panel Kiri: Pengeluaran vs Backlog 1 ---
    style_axes(ax1, grid_axis="both")
    x = df["exp_2026"].to_numpy()
    y1 = df["b1_2026"].to_numpy()
    m1, c1 = np.polyfit(x, y1, 1)
    xs = np.linspace(x.min() - 400, x.max() + 400, 100)
    ax1.plot(xs, m1 * xs + c1, color="#D97706", linestyle="--", linewidth=1.8, alpha=0.85, label="Garis tren linier")
    ax1.scatter(x, y1, s=62, color="#D97706", edgecolor="white", linewidth=0.9, alpha=0.9, zorder=4)

    ax1.text(
        0.04,
        0.95,
        f"Korelasi Pearson:\nr = +{fmt_id(r1, 3)} (positif kuat)\nn = 38 provinsi",
        transform=ax1.transAxes,
        fontsize=9.2,
        fontweight="bold",
        color="#92400E",
        va="top",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#FFFBEB", edgecolor="#FCD34D"),
    )

    # Label outlier panel kiri dengan offset presisi
    annot_left = {
        "DKI Jakarta": (-65, -20),
        "Sumatera Barat": (-70, 10),
        "Sumatera Utara": (10, 8),
        "Kep. Riau": (-65, -18),
        "Papua Pegunungan": (10, 8),
        "DI Yogyakarta": (8, -14),
        "Jawa Barat": (8, 8),
    }
    for _, row in df.iterrows():
        name = row["prov_label"]
        if name in annot_left:
            dx, dy = annot_left[name]
            is_key = name in ("DKI Jakarta", "Papua Pegunungan")
            ax1.annotate(
                f"{name}\n({fmt_id(row['b1_2026'], 1)}%)" if is_key else name,
                xy=(row["exp_2026"], row["b1_2026"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=8.3 if is_key else 7.8,
                fontweight="bold" if is_key else "medium",
                color="#0F172A",
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.75),
            )

    ax1.set_xlabel("Pengeluaran per Kapita 2026 (Ribu Rp / Orang / Tahun)", fontsize=9.5, fontweight="semibold")
    ax1.set_ylabel("Backlog 1 — Bukan Milik Sendiri (%, 2026)", fontsize=9.5, fontweight="semibold")
    ax1.set_title("A. Daya Beli vs Backlog 1 (Tekanan Kepemilikan Urban)", fontsize=10.8, fontweight="bold", loc="left", pad=8)
    ax1.set_xlim(4800, 23000)
    ax1.set_ylim(-1, 44)
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: fmt_int_id(v)))

    # --- Panel Kanan: Pengeluaran vs Backlog 2 ---
    style_axes(ax2, grid_axis="both")
    y2 = df["b2_2026"].to_numpy()
    m2, c2 = np.polyfit(x, y2, 1)
    ax2.plot(xs, m2 * xs + c2, color="#E11D48", linestyle="--", linewidth=1.8, alpha=0.85, label="Garis tren linier")
    ax2.scatter(x, y2, s=62, color="#E11D48", edgecolor="white", linewidth=0.9, alpha=0.9, zorder=4)

    ax2.text(
        0.96,
        0.95,
        f"Korelasi Pearson:\nr = {fmt_id(r2, 3)} (negatif)\nn = 38 provinsi",
        transform=ax2.transAxes,
        fontsize=9.2,
        fontweight="bold",
        color="#9F1239",
        va="top",
        ha="right",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#FFF1F2", edgecolor="#FDA4AF"),
    )

    annot_right = {
        "Papua Pegunungan": (14, -10),
        "Papua Tengah": (12, 6),
        "Kep. Bangka Belitung": (10, 6),
        "Papua Selatan": (12, 4),
        "DKI Jakarta": (-78, 12),
        "DI Yogyakarta": (-20, -20),
        "Bali": (-28, -22),
        "Jawa Barat": (10, 8),
    }
    for _, row in df.iterrows():
        name = row["prov_label"]
        if name in annot_right:
            dx, dy = annot_right[name]
            is_key = name in ("DKI Jakarta", "Papua Pegunungan", "Kep. Bangka Belitung")
            ax2.annotate(
                f"{name}\n({fmt_id(row['b2_2026'], 1)}%)" if is_key else name,
                xy=(row["exp_2026"], row["b2_2026"]),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=8.3 if is_key else 7.8,
                fontweight="bold" if is_key else "medium",
                color="#0F172A",
                arrowprops=dict(arrowstyle="-", color="#64748B", lw=0.75),
            )

    ax2.set_xlabel("Pengeluaran per Kapita 2026 (Ribu Rp / Orang / Tahun)", fontsize=9.5, fontweight="semibold")
    ax2.set_ylabel("Backlog 2 — Rumah Tidak Layak Huni (%, 2026)", fontsize=9.5, fontweight="semibold")
    ax2.set_title("B. Daya Beli vs Backlog 2 (Tekanan Kualitas Fisik Hunian)", fontsize=10.8, fontweight="bold", loc="left", pad=8)
    ax2.set_xlim(4800, 23000)
    ax2.set_ylim(0, 100)
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: fmt_int_id(v)))

    fig.suptitle(
        "Polarisasi Masalah Hunian di 38 Provinsi: Korelasi Berlawanan Daya Beli terhadap Backlog 1 vs Backlog 2",
        fontsize=12.8,
        fontweight="bold",
        y=0.975,
    )
    fig.text(
        0.02,
        0.014,
        "Sumber: BPS — gold_socioeconomic (pengeluaran_per_kapita, 2026) & gold_housing_backlog (backlog_1 & backlog_2, 2026). "
        "Keduanya dipisah karena mencerminkan fenomena kebijakan yang berlawanan.",
        fontsize=8,
        color="#64748B",
    )

    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.935])
    out = OUT_DIR / "fig3_korelasi_sosioekonomi_vs_backlog.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def fig4_backlog2_persen_vs_volume() -> Path:
    bl = pd.read_parquet(PARQUET / "gold_housing_backlog.parquet")
    p26 = bl[
        (bl["geography_level"] == "province")
        & (~bl["is_national_aggregate"])
        & (bl["observation_year"] == 2026)
        & (bl["backlog_type"] == "backlog_2")
    ].copy()

    top_pct = p26.sort_values("backlog_pct", ascending=False).head(10).sort_values("backlog_pct", ascending=True)
    top_hh = p26.sort_values("backlog_households_thousand", ascending=False).head(10).sort_values(
        "backlog_households_thousand", ascending=True
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 6.2))

    # --- Panel Kiri: Top 10 berdasarkan Persentase (%) ---
    style_axes(ax1, grid_axis="x")
    y1 = np.arange(len(top_pct))
    colors1 = ["#E11D48" if "Papua" in n else "#FB7185" for n in top_pct["geography_name"]]
    ax1.barh(y1, top_pct["backlog_pct"], color=colors1, height=0.66)
    for i, (_, r) in enumerate(top_pct.iterrows()):
        ax1.text(
            r["backlog_pct"] + 1.2,
            i,
            f"{fmt_id(r['backlog_pct'], 2)}%  ({fmt_id(r['backlog_households_thousand'], 1)} rb RT)",
            va="center",
            fontsize=8.1,
            fontweight="semibold",
        )
    ax1.set_yticks(y1)
    ax1.set_yticklabels(top_pct["geography_name"], fontsize=8.8)
    ax1.set_xlim(0, 126)
    ax1.set_xlabel("Persentase Rumah Tangga Backlog 2 (%)", fontsize=9.5, fontweight="semibold")
    ax1.set_title("A. Top 10 Provinsi menurut Persentase (%)", fontsize=10.8, fontweight="bold", loc="left", pad=8)

    # --- Panel Kanan: Top 10 berdasarkan Volume Absolut (Ribu RT) ---
    style_axes(ax2, grid_axis="x")
    y2 = np.arange(len(top_hh))
    java_provs = {"Jawa Barat", "Jawa Timur", "Jawa Tengah", "DKI Jakarta", "Banten"}
    colors2 = ["#4F46E5" if n in java_provs else "#818CF8" for n in top_hh["geography_name"]]
    ax2.barh(y2, top_hh["backlog_households_thousand"], color=colors2, height=0.66)
    for i, (_, r) in enumerate(top_hh.iterrows()):
        ax2.text(
            r["backlog_households_thousand"] + 70,
            i,
            f"{fmt_id(r['backlog_households_thousand'], 1)} rb RT  ({fmt_id(r['backlog_pct'], 1)}%)",
            va="center",
            fontsize=8.1,
            fontweight="semibold",
        )
    ax2.set_yticks(y2)
    ax2.set_yticklabels(top_hh["geography_name"], fontsize=8.8)
    ax2.set_xlim(0, 6250)
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: fmt_int_id(v)))
    ax2.set_xlabel("Volume Absolut Backlog 2 (Ribu Rumah Tangga)", fontsize=9.5, fontweight="semibold")
    ax2.set_title("B. Top 10 Provinsi menurut Volume Absolut (Ribu RT)", fontsize=10.8, fontweight="bold", loc="left", pad=8)

    fig.suptitle(
        "Kontras Backlog 2 (2026) — Papua Dominan secara Persentase, Pulau Jawa Dominan secara Volume Absolut",
        fontsize=12.6,
        fontweight="bold",
        y=0.975,
    )
    fig.text(
        0.02,
        0.014,
        "Sumber: BPS Statistik Perumahan 2026 (gold_housing_backlog, backlog_2 = pemilik rumah tidak layak huni, 38 provinsi). "
        "Menjadi dasar kewajiban toggle satuan (% vs Ribu RT) di dashboard.",
        fontsize=8,
        color="#64748B",
    )

    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.935])
    out = OUT_DIR / "fig4_backlog2_persen_vs_volume.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def fig5_supply_tapera_state_year() -> Path:
    sup = pd.read_parquet(PARQUET / "gold_supply_project_latest.parquet")
    by_year = (
        sup.groupby("state_year")
        .agg(
            fresh=("is_stale", lambda s: int((~s).sum())),
            stale=("is_stale", "sum"),
            total=("supply_project_latest_key", "count"),
        )
        .reset_index()
        .sort_values("state_year")
    )

    total_all = int(len(sup))
    fresh_all = int((~sup["is_stale"]).sum())
    stale_all = int(sup["is_stale"].sum())
    fresh_pct = fresh_all / total_all * 100.0
    stale_pct = stale_all / total_all * 100.0

    fig, ax = plt.subplots(figsize=(11.2, 6.0))
    style_axes(ax, grid_axis="y")

    x = np.arange(len(by_year))
    w = 0.58

    ax.bar(
        x,
        by_year["fresh"],
        width=w,
        color="#059669",
        label=f"Segar / Aktif ≤ 12 bulan (is_stale = False): {fmt_int_id(fresh_all)} proyek ({fmt_id(fresh_pct, 1)}%)",
    )
    ax.bar(
        x,
        by_year["stale"],
        width=w,
        bottom=by_year["fresh"],
        color="#94A3B8",
        label=f"Stale / Usang > 12 bulan (is_stale = True): {fmt_int_id(stale_all)} proyek ({fmt_id(stale_pct, 1)}%)",
    )

    # Label angka total di atas setiap batang
    for i, r in by_year.iterrows():
        tot = int(r["total"])
        share = tot / total_all * 100.0
        ax.text(
            i,
            tot + 320,
            f"{fmt_int_id(tot)}\n({fmt_id(share, 1)}%)",
            ha="center",
            va="bottom",
            fontsize=8.6,
            fontweight="bold",
            color="#0F172A",
        )

    # Kotak peringatan semantik
    ax.text(
        0.025,
        0.84,
        "Implikasi Tata Kelola Data (Governance):\n"
        "• Tanggal pencatatan tersebar lintas 7 tahun (2020–2026 / 78 bulan)\n"
        "• 47,5% proyek (16.361) tidak diperbarui > 12 bulan (stale)\n"
        "• BUKAN snapshot stok rumah tersedia (is_stock_snapshot = False)\n"
        "• Dashboard WAJIB menyediakan filter is_stale & menampilkan state_as_of",
        transform=ax.transAxes,
        fontsize=8.6,
        va="top",
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#FFF1F2", edgecolor="#FDA4AF", alpha=0.96),
        color="#881337",
    )

    ax.set_xticks(x)
    ax.set_xticklabels([str(y) for y in by_year["state_year"]], fontsize=10, fontweight="bold")
    ax.set_ylim(0, 19800)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: fmt_int_id(v)))
    ax.set_xlabel("Tahun Status Terakhir Tercatat (state_year)", fontsize=10, fontweight="bold")
    ax.set_ylabel("Jumlah Proyek Tercatat", fontsize=10, fontweight="bold")

    fig.text(
        0.082,
        0.952,
        "Distribusi 34.470 Proyek BP Tapera menurut Tahun Pencatatan Terakhir & Status Kesegaran Data",
        fontsize=12.4,
        fontweight="bold",
        color="#0F172A",
    )
    fig.text(
        0.082,
        0.912,
        "Tabel gold_supply_project_latest · Rentang state_as_of: 2020-06 s.d. 2026-11 · Median umur data: 11 bulan",
        fontsize=9.1,
        color="#475569",
    )
    ax.legend(
        loc="upper left",
        bbox_to_anchor=(0.015, 0.995),
        frameon=True,
        facecolor="white",
        edgecolor="#CBD5E1",
        fontsize=8.8,
    )
    fig.text(
        0.082,
        0.014,
        "Sumber: BP Tapera SUP-001 (CC-BY-4.0), tabel gold_supply_project_latest. Nilai merepresentasikan proyek dengan status tercatat terakhir, bukan stok.",
        fontsize=8,
        color="#64748B",
    )

    fig.tight_layout(rect=[0.0, 0.035, 1.0, 0.892])
    out = OUT_DIR / "fig5_supply_tapera_state_year_stale.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generated = [
        fig1_indeks_nasional(),
        fig2_peringkat_17_kota(),
        fig3_sosioekonomi_vs_backlog(),
        fig4_backlog2_persen_vs_volume(),
        fig5_supply_tapera_state_year(),
    ]
    print("=== 5 VISUALISASI EDA TAHAP 2 BERHASIL DIBUAT (300 DPI) ===")
    for p in generated:
        print(f"  [OK] {p.relative_to(ROOT)} ({p.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
