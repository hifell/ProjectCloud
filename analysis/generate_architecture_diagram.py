"""Generator Diagram Arsitektur End-to-End Platform IHMI (Minimalis, 1 Warna, 300 DPI JPG).

Desain bersih dan selaras dengan laporan akhir:
- Satu palet warna biru korporat yang konsisten.
- 6 tahapan end-to-end dengan percabangan paralel dari Gold ke jalur Analitik/Gold API (5A)
  dan jalur ML/MLOps/Prediction API (5B), lalu menyatu ke Dashboard Web IHMI (6).
- Fondasi infrastruktur cloud Microsoft Azure (France Central) & CI/CD di bagian bawah.

Keluaran: `docs/anggota_2/figures/arsitektur_end_to_end_ihmi.jpg`
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
OUT_JPG = ROOT / "docs" / "anggota_2" / "figures" / "arsitektur_end_to_end_ihmi.jpg"

# Satu palet warna biru seragam
NAVY = "#1E3A8A"
BLUE_MID = "#2563EB"
BLUE_BORDER = "#93C5FD"
BLUE_TINT = "#EFF6FF"
BLUE_CLOUD_BG = "#F5F9FF"
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#334155"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Segoe UI"],
        "figure.facecolor": "white",
    }
)


def draw_card(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    step_label: str,
    title: str,
    desc: str,
    hdr_h: float = 3.8,
    title_fs: float = 9.6,
    desc_fs: float = 8.1,
) -> None:
    card = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.25,rounding_size=0.95",
        facecolor="white",
        edgecolor=BLUE_BORDER,
        linewidth=1.5,
        zorder=2,
    )
    ax.add_patch(card)

    hdr = FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.25,rounding_size=0.85",
        facecolor=NAVY,
        edgecolor=NAVY,
        linewidth=1.0,
        zorder=3,
    )
    ax.add_patch(hdr)

    ax.text(
        x + w / 2,
        y + h - hdr_h / 2,
        step_label,
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color="white",
        zorder=4,
    )

    body_top = y + h - hdr_h
    ax.text(
        x + w / 2,
        body_top - 1.8,
        title,
        ha="center",
        va="top",
        fontsize=title_fs,
        fontweight="bold",
        color=NAVY,
        linespacing=1.22,
        zorder=4,
    )

    ax.text(
        x + w / 2,
        y + (body_top - y) * 0.36,
        desc,
        ha="center",
        va="center",
        fontsize=desc_fs,
        color=TEXT_MUTED,
        linespacing=1.42,
        zorder=4,
    )


def draw_source_card(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
) -> None:
    """Kartu khusus Tahap 1 berisi 3 sub-kotak sumber data resmi."""
    card = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.25,rounding_size=0.95",
        facecolor="white",
        edgecolor=BLUE_BORDER,
        linewidth=1.5,
        zorder=2,
    )
    ax.add_patch(card)

    hdr_h = 3.8
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.25,rounding_size=0.85",
        facecolor=NAVY,
        edgecolor=NAVY,
        linewidth=1.0,
        zorder=3,
    )
    ax.add_patch(hdr)

    ax.text(
        x + w / 2,
        y + h - hdr_h / 2,
        "TAHAP 1",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        color="white",
        zorder=4,
    )

    ax.text(
        x + w / 2,
        y + h - hdr_h - 1.5,
        "Sumber Data Resmi",
        ha="center",
        va="top",
        fontsize=9.6,
        fontweight="bold",
        color=NAVY,
        zorder=4,
    )

    sources = [
        "Bank Indonesia\n(SHPR / IHPR Primer)",
        "BPS\n(Backlog & Sosioekonomi)",
        "BP Tapera\n(Supply Proyek)",
    ]
    pill_w = w - 1.6
    pill_h = 3.6
    pill_gap = 1.15
    start_py = y + 1.25

    for idx, label in enumerate(reversed(sources)):
        py = start_py + idx * (pill_h + pill_gap)
        pill = FancyBboxPatch(
            (x + 0.8, py),
            pill_w,
            pill_h,
            boxstyle="round,pad=0.15,rounding_size=0.55",
            facecolor=BLUE_TINT,
            edgecolor=BLUE_BORDER,
            linewidth=1.0,
            zorder=3,
        )
        ax.add_patch(pill)
        ax.text(
            x + w / 2,
            py + pill_h / 2,
            label,
            ha="center",
            va="center",
            fontsize=7.8,
            fontweight="semibold",
            color=TEXT_DARK,
            linespacing=1.25,
            zorder=4,
        )


def draw_sub_card(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    step_label: str,
    title: str,
    desc: str,
) -> None:
    """Kartu paralel untuk Tahap 5A dan Tahap 5B."""
    card = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.22,rounding_size=0.85",
        facecolor="white",
        edgecolor=BLUE_BORDER,
        linewidth=1.5,
        zorder=2,
    )
    ax.add_patch(card)

    hdr_h = 2.7
    hdr = FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.22,rounding_size=0.75",
        facecolor=NAVY,
        edgecolor=NAVY,
        linewidth=1.0,
        zorder=3,
    )
    ax.add_patch(hdr)

    ax.text(
        x + w / 2,
        y + h - hdr_h / 2,
        step_label,
        ha="center",
        va="center",
        fontsize=8.3,
        fontweight="bold",
        color="white",
        zorder=4,
    )

    body_top = y + h - hdr_h
    ax.text(
        x + w / 2,
        body_top - 1.15,
        title,
        ha="center",
        va="top",
        fontsize=8.9,
        fontweight="bold",
        color=NAVY,
        zorder=4,
    )

    ax.text(
        x + w / 2,
        y + (body_top - y) * 0.34,
        desc,
        ha="center",
        va="center",
        fontsize=7.7,
        color=TEXT_MUTED,
        linespacing=1.35,
        zorder=4,
    )


def draw_cloud_card(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    desc: str,
) -> None:
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.22,rounding_size=0.8",
        facecolor="white",
        edgecolor=BLUE_BORDER,
        linewidth=1.3,
        zorder=3,
    )
    ax.add_patch(box)

    ax.text(
        x + w / 2,
        y + h - 2.1,
        title,
        ha="center",
        va="top",
        fontsize=9.4,
        fontweight="bold",
        color=NAVY,
        zorder=4,
    )

    ax.text(
        x + w / 2,
        y + 3.5,
        desc,
        ha="center",
        va="center",
        fontsize=8.2,
        color=TEXT_MUTED,
        linespacing=1.4,
        zorder=4,
    )


def draw_arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    dashed: bool = False,
    both: bool = False,
) -> None:
    style = "<|-|>,head_length=5.2,head_width=3.3" if both else "-|>,head_length=6.0,head_width=3.8"
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        color=BLUE_MID,
        linewidth=1.8 if not dashed else 1.4,
        linestyle="--" if dashed else "-",
        zorder=5,
    )
    ax.add_patch(arr)


def draw_branch_split(
    ax: plt.Axes,
    x_start: float,
    y_mid: float,
    x_end: float,
    y_top_target: float,
    y_bot_target: float,
) -> None:
    """Panah bercabang ortogonal dari Tahap 4 (Gold) ke Tahap 5A dan 5B."""
    x_mid = (x_start + x_end) / 2
    ax.plot([x_start, x_mid], [y_mid, y_mid], color=BLUE_MID, linewidth=1.8, zorder=5)
    ax.plot([x_mid, x_mid], [y_bot_target, y_top_target], color=BLUE_MID, linewidth=1.8, zorder=5)
    draw_arrow(ax, x_mid, y_top_target, x_end, y_top_target)
    draw_arrow(ax, x_mid, y_bot_target, x_end, y_bot_target)


def draw_branch_merge(
    ax: plt.Axes,
    x_start: float,
    y_top_src: float,
    y_bot_src: float,
    x_end: float,
    y_mid: float,
) -> None:
    """Panah menggabung ortogonal dari Tahap 5A dan 5B ke Tahap 6 (Dashboard)."""
    x_mid = (x_start + x_end) / 2
    ax.plot([x_start, x_mid], [y_top_src, y_top_src], color=BLUE_MID, linewidth=1.8, zorder=5)
    ax.plot([x_start, x_mid], [y_bot_src, y_bot_src], color=BLUE_MID, linewidth=1.8, zorder=5)
    ax.plot([x_mid, x_mid], [y_bot_src, y_top_src], color=BLUE_MID, linewidth=1.8, zorder=5)
    draw_arrow(ax, x_mid, y_mid, x_end, y_mid)


def main() -> None:
    fig, ax = plt.subplots(figsize=(16.5, 8.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 54)
    ax.axis("off")

    # === JUDUL DIAGRAM ===
    ax.text(
        50.0,
        51.0,
        "Arsitektur Sistem End-to-End — Indonesia Housing Market Intelligence (IHMI)",
        ha="center",
        va="center",
        fontsize=15.5,
        fontweight="bold",
        color=TEXT_DARK,
    )

    # === 6 KOLOM TAHAPAN UTAMA (ROW ATAS: y = 23.5 .. 46.5) ===
    # Total lebar = 5*13.4 + 15.8 + 5*2.4 = 94.8 (sejajar penuh dengan kotak Azure 2.6..97.4)
    widths = [13.4, 13.4, 13.4, 13.4, 15.8, 13.4]
    gap = 2.4
    start_x = 2.6
    y_top = 23.5
    h_top = 23.0
    y_mid = y_top + h_top / 2

    xs = []
    curr_x = start_x
    for w in widths:
        xs.append(curr_x)
        curr_x += w + gap

    # Tahap 1: Sumber Data
    draw_source_card(ax, xs[0], y_top, widths[0], h_top)

    # Tahap 2: Bronze
    draw_card(
        ax,
        xs[1],
        y_top,
        widths[1],
        h_top,
        "TAHAP 2",
        "Bronze Layer\n(Data Mentah)",
        "33 berkas asli (~167 MB)\nZIP, XLSX, PDF, CSV, JSON\n\nVerifikasi integritas\nChecksum SHA-256",
    )

    # Tahap 3: Silver
    draw_card(
        ax,
        xs[2],
        y_top,
        widths[2],
        h_top,
        "TAHAP 3",
        "Silver Layer\n(Spark + Delta)",
        "Ekstraksi dokumen &\npemetaan wilayah CACM\n\n18 tabel Delta (ACID)\n348.117 baris terstandar",
    )

    # Tahap 4: Gold
    draw_card(
        ax,
        xs[3],
        y_top,
        widths[3],
        h_top,
        "TAHAP 4",
        "Gold Layer\n(Parquet Snappy)",
        "10 tabel (3 dimensi,\n6 fakta, 1 karantina)\n\nValidasi 128 kontrak\n& uji Idempotency",
    )

    # Tahap 5A & 5B: Percabangan Read-Only paralel
    h_sub = 10.6
    sub_gap = 1.8
    y_5b = y_top
    y_5a = y_top + h_sub + sub_gap

    draw_sub_card(
        ax,
        xs[4],
        y_5a,
        widths[4],
        h_sub,
        "TAHAP 5A",
        "Analitik KPI & Gold API",
        "EDA, 25 KPI (3 Pilar) &\nREST API Gold (14 rute, LRU cache)",
    )
    draw_sub_card(
        ax,
        xs[4],
        y_5b,
        widths[4],
        h_sub,
        "TAHAP 5B",
        "ML, MLOps & Prediction API",
        "Forecasting IHPR (h = 1, 2, 4),\nDrift (PSI/KS) & FastAPI",
    )

    # Tahap 6: Dashboard Web IHMI
    draw_card(
        ax,
        xs[5],
        y_top,
        widths[5],
        h_top,
        "TAHAP 6",
        "Dashboard Web\nIHMI (5 Modul)",
        "Overview, Market, Policy,\nSupply, & Predict\n\nAudit Tata Kelola\n& Provenance",
    )

    # Panah horizontal Tahap 1 -> 2 -> 3 -> 4
    for i in range(3):
        draw_arrow(ax, xs[i] + widths[i] + 0.3, y_mid, xs[i + 1] - 0.3, y_mid)

    # Panah bercabang Tahap 4 -> 5A & 5B
    draw_branch_split(
        ax,
        xs[3] + widths[3] + 0.3,
        y_mid,
        xs[4] - 0.3,
        y_5a + h_sub / 2,
        y_5b + h_sub / 2,
    )

    # Panah menggabung Tahap 5A & 5B -> Tahap 6
    draw_branch_merge(
        ax,
        xs[4] + widths[4] + 0.3,
        y_5a + h_sub / 2,
        y_5b + h_sub / 2,
        xs[5] - 0.3,
        y_mid,
    )

    # === LAPISAN INFRASTRUKTUR CLOUD AZURE (ROW BAWAH: y = 2.2 .. 18.8) ===
    cloud_box = FancyBboxPatch(
        (2.6, 2.2),
        94.8,
        16.6,
        boxstyle="round,pad=0.3,rounding_size=1.1",
        facecolor=BLUE_CLOUD_BG,
        edgecolor=BLUE_MID,
        linewidth=1.6,
        zorder=1,
    )
    ax.add_patch(cloud_box)

    cloud_hdr = FancyBboxPatch(
        (2.6, 15.1),
        94.8,
        3.7,
        boxstyle="round,pad=0.25,rounding_size=0.9",
        facecolor=NAVY,
        edgecolor=NAVY,
        linewidth=1.0,
        zorder=2,
    )
    ax.add_patch(cloud_hdr)

    ax.text(
        50.0,
        16.95,
        "INFRASTRUKTUR CLOUD — MICROSOFT AZURE (FRANCE CENTRAL) & CI/CD",
        ha="center",
        va="center",
        fontsize=10.0,
        fontweight="bold",
        color="white",
        zorder=3,
    )

    cloud_cards = [
        (
            "ADLS Gen2 & Key Vault",
            "Penyimpanan Lakehouse terpusat\n(Bronze, Silver, Gold) & RBAC.",
        ),
        (
            "Synapse Spark & Data Factory",
            "Pemrosesan batch skala besar &\npenjadwalan pipeline otomatis.",
        ),
        (
            "Azure Functions",
            "Layanan serverless untuk Gold API\n& Prediction API (Python v2).",
        ),
        (
            "Static Web Apps & CI/CD",
            "Hosting dashboard web interaktif\n& pengujian kode otomatis.",
        ),
    ]

    cw = 21.4
    cgap = 2.0
    cstart_x = 4.2
    cy = 3.7
    ch = 9.9

    for i, (ctitle, cdesc) in enumerate(cloud_cards):
        cx = cstart_x + i * (cw + cgap)
        draw_cloud_card(ax, cx, cy, cw, ch, ctitle, cdesc)

    # Panah vertikal putus-putus menghubungkan 6 kolom ke lapisan Azure
    for x_col, w_col in zip(xs, widths):
        cx = x_col + w_col / 2
        draw_arrow(ax, cx, y_top - 0.4, cx, 19.25, dashed=True, both=True)

    OUT_JPG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        OUT_JPG,
        dpi=300,
        format="jpeg",
        bbox_inches="tight",
        pad_inches=0.3,
        pil_kwargs={"quality": 95, "optimize": True},
    )
    plt.close(fig)
    print(f"[OK] Diagram arsitektur end-to-end tersimpan: {OUT_JPG} ({OUT_JPG.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()