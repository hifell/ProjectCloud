"""Generator Presentasi PowerPoint (.pptx) 12 Slide (16:9) — Platform IHMI.

Menghasilkan file presentasi siap pakai untuk presentasi proyek akhir mata kuliah
Teknologi Cloud untuk Big Data dan Data Analitik (TCBA) — S1 Sains Data UNS:
- Tema konsisten Biru Navy korporat (#1E3A8A) & kanvas putih bersih.
- Menyematkan seluruh visualisasi 300 DPI (diagram arsitektur end-to-end, 5 grafik EDA,
  dan 2 grafik evaluasi ML dari branch main) dengan rasio aspek terjaga 100%.
- Dilengkapi Speaker Notes pada setiap slide untuk panduan presentasi tim.

Keluaran: `docs/anggota_2/Presentasi_IHMI_ProjectCloud.pptx`
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
OUT_PPTX = ROOT / "docs" / "anggota_2" / "Presentasi_IHMI_ProjectCloud.pptx"

# Palet Warna Konsisten (Biru Navy Korporat)
C_NAVY_DARK = RGBColor(0x0F, 0x17, 0x2A)
C_NAVY = RGBColor(0x1E, 0x3A, 0x8A)
C_BLUE = RGBColor(0x25, 0x63, 0xEB)
C_BLUE_LIGHT = RGBColor(0xEF, 0xF6, 0xFF)
C_BLUE_BORDER = RGBColor(0x93, 0xC5, 0xFD)
C_SLATE_BG = RGBColor(0xF8, 0xFA, 0xFC)
C_SLATE_BORDER = RGBColor(0xCB, 0xD5, 0xE1)
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)
C_MUTED = RGBColor(0x47, 0x55, 0x69)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_EMERALD = RGBColor(0x04, 0x78, 0x57)
C_EMERALD_BG = RGBColor(0xEC, 0xFD, 0xF5)
C_AMBER = RGBColor(0xB4, 0x53, 0x09)
C_AMBER_BG = RGBColor(0xFF, 0xFB, 0xEB)
C_ROSE = RGBColor(0xBE, 0x12, 0x3C)
C_ROSE_BG = RGBColor(0xFF, 0xF1, 0xF2)

FONT_MAIN = "Calibri"


def load_asset_bytes(rel_path: str) -> bytes:
    """Ambil file gambar dari disk; jika belum ada di branch aktif, cari di branch git lain."""
    local = ROOT / rel_path
    if local.exists():
        return local.read_bytes()
    for ref in ("main", "feat/anggota-2-data-analyst-frontend", "origin/main", "origin/feat/anggota-2-data-analyst-frontend"):
        try:
            res = subprocess.run(
                ["git", "show", f"{ref}:{rel_path}"],
                cwd=str(ROOT),
                capture_output=True,
                check=True,
            )
            if res.stdout:
                return res.stdout
        except Exception:
            continue
    raise FileNotFoundError(f"Asset visual tidak ditemukan di disk maupun branch git: {rel_path}")


def add_picture_fit(
    slide,
    img_bytes: bytes,
    left: float,
    top: float,
    max_w: float,
    max_h: float,
    center: bool = True,
) -> None:
    """Tempel gambar mempertahankan aspect ratio asli tanpa distorsi."""
    im = Image.open(io.BytesIO(img_bytes))
    iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2 if center else left
    y = top + (max_h - h) / 2 if center else top
    slide.shapes.add_picture(io.BytesIO(img_bytes), Inches(x), Inches(y), Inches(w), Inches(h))


def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    left: float,
    top: float,
    w: float,
    h: float,
    fill_color: RGBColor,
    line_color: RGBColor | None = None,
    line_pt: float = 1.0,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.08
    return shp


def add_text(
    slide,
    left: float,
    top: float,
    w: float,
    h: float,
    text: str,
    size: int = 14,
    bold: bool = False,
    color: RGBColor = C_TEXT,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(
    slide,
    left: float,
    top: float,
    w: float,
    h: float,
    items: list[tuple[str, str]],
    size: int = 13,
    space_after: int = 6,
    color: RGBColor = C_TEXT,
):
    """Tambah daftar bullet dengan prefix tebal + isi reguler."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r0 = p.add_run()
        r0.text = "• "
        r0.font.name = FONT_MAIN
        r0.font.size = Pt(size)
        r0.font.bold = True
        r0.font.color.rgb = C_BLUE

        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = color

        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_MAIN
        r2.font.size = Pt(size)
        r2.font.bold = False
        r2.font.color.rgb = C_MUTED if lead else color
    return tb


def add_header(slide, section_tag: str, title: str, slide_num: int) -> None:
    set_slide_bg(slide, C_WHITE)
    # Top slim navy bar
    add_rect(slide, 0, 0, 13.333, 0.14, C_NAVY)
    # Section badge
    add_rect(slide, 0.6, 0.34, 2.9, 0.32, C_BLUE_LIGHT, C_BLUE_BORDER, 0.8, rounded=True)
    add_text(
        slide,
        0.65,
        0.35,
        2.8,
        0.3,
        section_tag.upper(),
        size=10,
        bold=True,
        color=C_NAVY,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    # Slide title
    add_text(slide, 0.6, 0.72, 11.8, 0.58, title, size=24, bold=True, color=C_TEXT)
    # Thin divider
    add_rect(slide, 0.6, 1.32, 12.13, 0.02, C_SLATE_BORDER)
    # Footer bar
    add_text(
        slide,
        0.6,
        7.12,
        9.5,
        0.28,
        "Indonesia Housing Market Intelligence (IHMI) · S1 Sains Data UNS · TCBA 2026",
        size=9,
        color=C_MUTED,
    )
    add_text(
        slide,
        11.8,
        7.12,
        0.93,
        0.28,
        f"{slide_num} / 12",
        size=9,
        bold=True,
        color=C_NAVY,
        align=PP_ALIGN.RIGHT,
    )


def set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build_presentation() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: COVER
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_NAVY_DARK)
    add_rect(s1, 0, 0, 0.35, 7.5, C_BLUE)
    add_rect(s1, 0.35, 0, 12.983, 0.12, C_NAVY)

    add_rect(s1, 0.9, 0.95, 5.4, 0.42, C_NAVY, C_BLUE, 1.0, rounded=True)
    add_text(
        s1,
        1.0,
        0.97,
        5.2,
        0.38,
        "TEKNOLOGI CLOUD UNTUK BIG DATA & DATA ANALITIK (TCBA)",
        size=11,
        bold=True,
        color=C_BLUE_BORDER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    add_text(
        s1,
        0.9,
        1.65,
        11.5,
        1.5,
        "Indonesia Housing Market Intelligence\n& Decision Support System (IHMI)",
        size=38,
        bold=True,
        color=C_WHITE,
    )
    add_text(
        s1,
        0.9,
        3.25,
        10.8,
        0.8,
        "Platform Intelijen Pasar Perumahan Indonesia Berbasis Medallion Architecture,\nForecasting Indeks Harga Properti (IHPR), dan Dashboard Web Interaktif",
        size=17,
        color=RGBColor(0xCB, 0xD5, 0xE1),
    )

    # 3 Team Member Cards
    members = [
        ("Thufail Syarif Al Wafi", "L0224038", "Data Engineer & Cloud Engineer"),
        ("Talitha Sukma Mahardika", "L0224037", "Data Analyst & Frontend Developer"),
        ("Gloria Dana Praisylia", "L0224043", "Data Scientist & Backend/ML Engineer"),
    ]
    for i, (name, nim, role) in enumerate(members):
        cx = 0.9 + i * 3.92
        add_rect(s1, cx, 4.45, 3.68, 1.45, RGBColor(0x1E, 0x29, 0x3B), C_BLUE, 1.0, rounded=True)
        add_text(s1, cx + 0.2, 4.62, 3.3, 0.38, name, size=15, bold=True, color=C_WHITE)
        add_text(s1, cx + 0.2, 5.02, 3.3, 0.3, nim, size=12, bold=True, color=C_BLUE_BORDER)
        add_text(s1, cx + 0.2, 5.36, 3.3, 0.35, role, size=11, color=RGBColor(0xCB, 0xD5, 0xE1))

    add_text(
        s1,
        0.9,
        6.38,
        11.5,
        0.5,
        "Program Studi S1 Sains Data · Fakultas Teknologi Informasi dan Sains Data · Universitas Sebelas Maret · 2026",
        size=12,
        color=RGBColor(0x94, 0xA3, 0xB8),
    )
    set_notes(
        s1,
        "Buka presentasi dengan memperkenalkan judul proyek IHMI, 3 anggota tim beserta peran masing-masing, "
        "dan sampaikan bahwa hari ini tim akan memaparkan alur end-to-end mulai dari pipeline data & Azure, "
        "hasil analisis EDA & KPI, pemodelan ML, hingga demo live dashboard interaktif.",
    )

    # =========================================================================
    # SLIDE 2: LATAR BELAKANG & 3 FOKUS SISTEM
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "01 · Latar Belakang & Tujuan", "Menyatukan Data Properti Terfragmentasi Menjadi Keputusan Terukur", 2)

    add_rect(s2, 0.6, 1.52, 12.13, 0.95, C_SLATE_BG, C_SLATE_BORDER, 1.0, rounded=True)
    add_text(
        s2,
        0.85,
        1.64,
        11.6,
        0.72,
        "Masalah Utama: Data pasar perumahan Indonesia tersebar di berbagai lembaga dengan format, periode, dan kode wilayah yang tidak seragam (PDF, XLSX, ZIP, CSV) sehingga sulit dianalisis lintas dimensi secara jujur dan akurat.",
        size=14,
        color=C_TEXT,
    )

    pillars = [
        (
            "1. Market Intelligence",
            "Memahami arah pergerakan indeks dan laju pertumbuhan harga properti primer (YoY/QoQ) lintas 17 kota BI dan 4 tipe bangunan (basis 2018=100).",
            "Sumber: Bank Indonesia SHPR",
        ),
        (
            "2. Housing Policy Intelligence",
            "Memetakan kesenjangan kepemilikan (Backlog 1), ketidaklayakan hunian (Backlog 2), kualitas permukiman, daya beli, dan aktivitas proyek Tapera.",
            "Sumber: BPS & BP Tapera",
        ),
        (
            "3. Predictive Analytics",
            "Memproyeksikan perkembangan indeks harga properti regional multi-horizon (1, 2, dan 4 triwulan) beserta pemantauan drift model.",
            "Model Champion: Ridge Panel",
        ),
    ]
    for i, (ptitle, pbody, psrc) in enumerate(pillars):
        px = 0.6 + i * 4.12
        add_rect(s2, px, 2.75, 3.88, 3.05, C_WHITE, C_BLUE_BORDER, 1.4, rounded=True)
        add_rect(s2, px, 2.75, 3.88, 0.62, C_NAVY, C_NAVY, 1.0, rounded=True)
        add_text(s2, px + 0.18, 2.86, 3.52, 0.42, ptitle, size=15, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
        add_text(s2, px + 0.2, 3.55, 3.48, 1.55, pbody, size=13, color=C_MUTED)
        add_rect(s2, px + 0.2, 5.2, 3.48, 0.42, C_BLUE_LIGHT, C_BLUE_BORDER, 0.8, rounded=True)
        add_text(s2, px + 0.28, 5.24, 3.32, 0.34, psrc, size=11, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_rect(s2, 0.6, 6.08, 12.13, 0.78, C_BLUE_LIGHT, C_BLUE_BORDER, 1.0, rounded=True)
    add_text(
        s2,
        0.85,
        6.18,
        11.6,
        0.58,
        "Prinsip Inti Proyek: Seluruh analisis dan prediksi menggunakan Indeks IHPR (2018=100) — bukan klaim harga nominal Rupiah dan bukan klaim stok rumah tersedia — demi integritas data yang dapat dipertanggungjawabkan.",
        size=12.5,
        bold=True,
        color=C_NAVY,
        valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s2,
        "Tekankan bahwa proyek ini menjawab tiga pilar sekaligus: dinamika pasar harga (BI), isu kebijakan "
        "backlog & kelayakan hunian (BPS + Tapera), serta prediksi indeks harga regional. Jelaskan sejak awal "
        "bahwa target kita adalah indeks (2018=100) sesuai ketersediaan data resmi.",
    )

    # =========================================================================
    # SLIDE 3: ARSITEKTUR SISTEM END-TO-END
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "02 · Arsitektur Sistem", "Arsitektur End-to-End: Lakehouse Medallion hingga Cloud Microsoft Azure", 3)

    arch_bytes = load_asset_bytes("docs/anggota_2/figures/arsitektur_end_to_end_ihmi.jpg")
    if arch_bytes:
        add_picture_fit(s3, arch_bytes, 0.55, 1.45, 12.23, 5.15)
    add_rect(s3, 0.6, 6.62, 12.13, 0.42, C_SLATE_BG, C_SLATE_BORDER, 0.8, rounded=True)
    add_text(
        s3,
        0.8,
        6.66,
        11.73,
        0.34,
        "Portabilitas 1:1 Lokal ↔ Cloud: Logika pemrosesan, API Gold (route), FastAPI ML (AsgiFunctionApp), dan Frontend SPA identik antara lokal dan Azure.",
        size=11.5,
        bold=True,
        color=C_NAVY,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s3,
        "Jelaskan alur dari kiri ke kanan: Tahap 1 Sumber Resmi (BI, BPS, Tapera) -> Tahap 2 Bronze (33 berkas "
        "checksum SHA-256) -> Tahap 3 Silver (Spark + Delta 18 tabel) -> Tahap 4 Gold (10 tabel Parquet, 128 kontrak) "
        "-> bercabang paralel ke Tahap 5A (Analitik KPI & Gold API) dan Tahap 5B (ML, MLOps & Prediction API) "
        "-> menyatu di Tahap 6 Dashboard Web IHMI, ditopang infrastruktur Cloud Microsoft Azure (France Central).",
    )

    # =========================================================================
    # SLIDE 4: DATA ENGINEERING & INFRASTRUKTUR AZURE
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "03 · Data Engineering & Cloud", "Pipeline Medallion Tervalidasi & Provisioning Cloud Azure (France Central)", 4)

    # Left Card: Medallion & Validation
    add_rect(s4, 0.6, 1.52, 6.0, 5.3, C_WHITE, C_SLATE_BORDER, 1.2, rounded=True)
    add_rect(s4, 0.6, 1.52, 6.0, 0.55, C_NAVY, C_NAVY, 1.0, rounded=True)
    add_text(s4, 0.8, 1.6, 5.6, 0.38, "Medallion Data Pipeline & Validasi Kontrak", size=14, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)

    add_bullets(
        s4,
        0.82,
        2.22,
        5.55,
        3.2,
        [
            ("Bronze Reproducible:", "33 berkas resmi (~167 MB) BI, BPS (PDF & tabel), dan Tapera dengan manifest SHA-256."),
            ("Silver Layer (PySpark + Delta):", "18 tabel ACID (348.117 baris), pemetaan geografi CACM, & rekonsiliasi 514 kab/kota."),
            ("Gold Layer (Parquet Snappy):", "10 tabel siap pakai (3 dimensi, 6 fakta, 1 karantina exceptions) + Gold API 14 rute."),
            ("Validator Kontrak Otomatis:", "124 PASS · 4 WARNING (keputusan provisional D1-f, D2, D3, D4) · 0 FAIL."),
        ],
        size=13,
        space_after=10,
    )

    add_rect(s4, 0.85, 5.68, 5.5, 0.88, C_EMERALD_BG, C_EMERALD, 1.0, rounded=True)
    add_text(
        s4,
        1.0,
        5.78,
        5.2,
        0.68,
        "124 PASS  |  4 WARNING (Provisional)  |  0 FAIL\nSelftest Gold API Lokal: 14 / 14 Rute OK",
        size=13,
        bold=True,
        color=C_EMERALD,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right Card: Azure Cloud Provisioned
    add_rect(s4, 6.85, 1.52, 5.88, 5.3, C_BLUE_LIGHT, C_BLUE_BORDER, 1.2, rounded=True)
    add_rect(s4, 6.85, 1.52, 5.88, 0.55, C_BLUE, C_BLUE, 1.0, rounded=True)
    add_text(s4, 7.05, 1.6, 5.48, 0.38, "Infrastruktur Cloud Microsoft Azure (France Central)", size=14, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)

    azure_items = [
        ("ADLS Gen2 (stgprojectcloud)", "5 container: bronze, silver, gold, audit, metadata · HNS ON · Public Blob OFF", "PROVISIONED", C_EMERALD_BG, C_EMERALD),
        ("Synapse Workspace (ws-projectcloud)", "Spark Pool sparkpc (3 node, auto-pause 5 mnt) + 4 Notebook Spark", "PROVISIONED", C_EMERALD_BG, C_EMERALD),
        ("Data Factory & Key Vault", "adf-projectcloud (4 pipeline, trigger harian 02:00) + kv-projectcloud RBAC", "PROVISIONED", C_EMERALD_BG, C_EMERALD),
        ("Azure Functions & Static Web Apps", "app-consumption, azure_prediction_api (Python v2), frontend/dist", "SIAP DEPLOY", C_AMBER_BG, C_AMBER),
    ]
    for i, (t, d, st, sbg, sfg) in enumerate(azure_items):
        ay = 2.24 + i * 1.1
        add_rect(s4, 7.1, ay, 5.38, 0.96, C_WHITE, C_BLUE_BORDER, 0.9, rounded=True)
        add_text(s4, 7.25, ay + 0.08, 3.7, 0.32, t, size=12, bold=True, color=C_NAVY)
        add_text(s4, 7.25, ay + 0.42, 5.1, 0.48, d, size=10.5, color=C_MUTED)
        add_rect(s4, 11.1, ay + 0.1, 1.25, 0.28, sbg, sfg, 0.8, rounded=True)
        add_text(s4, 11.1, ay + 0.11, 1.25, 0.26, st, size=8.5, bold=True, color=sfg, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    set_notes(
        s4,
        "Bagian Anggota 1: Jelaskan ketangguhan pipeline Medallion (33 berkas -> 18 Silver Delta -> 10 Gold Parquet) "
        "dan sampaikan bahwa seluruh infrastruktur data Azure di France Central (ADLS 5 container, Synapse Spark, "
        "ADF, Key Vault) sudah ter-provision. Region France Central dipilih sesuai Azure Policy subscription.",
    )

    # =========================================================================
    # SLIDE 5: EDA 1 — MARKET INTELLIGENCE (BI)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "04 · Analisis Data — Market Intelligence", "Indeks Nasional Naik +9,99%; Kota Luar Jawa & Segmen Kecil Memimpin", 5)

    f1 = load_asset_bytes("docs/anggota_2/figures/fig1_indeks_nasional_per_tipe.png")
    f2 = load_asset_bytes("docs/anggota_2/figures/fig2_peringkat_17_kota_2026q3.png")
    if f1:
        add_picture_fit(s5, f1, 0.45, 1.48, 6.1, 4.35)
    if f2:
        add_picture_fit(s5, f2, 6.68, 1.48, 6.25, 4.35)

    chips5 = [
        ("Kenaikan Konsisten", "Indeks TOTAL nasional naik 100,94 → 111,02 (+9,99%); KECIL & MENENGAH unggul atas BESAR."),
        ("Dominasi Luar Jawa", "Pontianak (121,97), Pekanbaru (120,09; YoY +3,64%), dan Medan (117,91) melampaui Surabaya & Semarang."),
        ("Transparansi Kualitas", "16 baris anomali rebase Samarinda & 253 baris carried_forward ditandai eksplisit di visualisasi."),
    ]
    for i, (ct, cb) in enumerate(chips5):
        cx = 0.55 + i * 4.15
        add_rect(s5, cx, 5.95, 3.95, 1.0, C_SLATE_BG, C_SLATE_BORDER, 0.9, rounded=True)
        add_text(s5, cx + 0.14, 6.02, 3.67, 0.28, ct, size=11.5, bold=True, color=C_NAVY)
        add_text(s5, cx + 0.14, 6.3, 3.67, 0.6, cb, size=10, color=C_MUTED)

    set_notes(
        s5,
        "Bagian Anggota 2 (EDA Harga BI): Tunjukkan dua hal utama — di kiri, kenaikan harga primer nasional "
        "didorong rumah kecil dan menengah (bukan rumah mewah/besar); di kanan, kota luar Jawa justru memimpin "
        "level indeks dan pertumbuhan YoY. Tegaskan bahwa kita tidak merata-ratakan indeks antar kota.",
    )

    # =========================================================================
    # SLIDE 6: EDA 2 — HOUSING POLICY INTELLIGENCE (BPS)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "05 · Analisis Data — Policy Intelligence", "Polarisasi Hunian 38 Provinsi: Daya Beli Berkorelasi Berlawanan pada Backlog 1 vs 2", 6)

    f3 = load_asset_bytes("docs/anggota_2/figures/fig3_korelasi_sosioekonomi_vs_backlog.png")
    if f3:
        add_picture_fit(s6, f3, 0.5, 1.45, 12.33, 4.25)

    # 4 Quadrant Summary Strip
    quads = [
        ("Q1 · Tekanan Ganda (10 Prov.)", "DKI Jakarta, Jawa Barat, Kep. Riau, Papua...", C_ROSE_BG, C_ROSE),
        ("Q2 · Kepemilikan Urban (9 Prov.)", "Sumbar, Sumut, Riau, Kaltim, DIY...", C_AMBER_BG, C_AMBER),
        ("Q3 · Kualitas Hunian (9 Prov.)", "Papua Pegunungan, Papua Tengah, Babel, NTT...", C_BLUE_LIGHT, C_NAVY),
        ("Q4 · Relatif Terkendali (10 Prov.)", "Jateng, Jatim, Bali, Banten, Sulsel...", C_EMERALD_BG, C_EMERALD),
    ]
    for i, (qt, qd, qbg, qfg) in enumerate(quads):
        qx = 0.55 + i * 3.1
        add_rect(s6, qx, 5.85, 2.95, 1.08, qbg, qfg, 0.9, rounded=True)
        add_text(s6, qx + 0.12, 5.93, 2.71, 0.32, qt, size=10.5, bold=True, color=qfg)
        add_text(s6, qx + 0.12, 6.28, 2.71, 0.58, qd, size=9.8, color=C_TEXT)

    set_notes(
        s6,
        "Bagian Anggota 2 (Slide paling kuat untuk dosen!): Jelaskan bahwa scatter plot ini membuktikan secara "
        "empiris mengapa Backlog 1 dan Backlog 2 DILARANG dijumlahkan — korelasinya terhadap daya beli berlawanan "
        "(+0,614 vs -0,491). Dari temuan inilah kami merumuskan Matriks 4 Kuadran Kebijakan 38 Provinsi.",
    )

    # =========================================================================
    # SLIDE 7: KONTRAS BACKLOG 2 & TATA KELOLA SUPPLY TAPERA
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "06 · Supply Tapera & Tata Kelola Data", "Kontras Satuan Backlog, Kesegaran Data Tapera, dan Pagar Anti-Bias", 7)

    f4 = load_asset_bytes("docs/anggota_2/figures/fig4_backlog2_persen_vs_volume.png")
    f5 = load_asset_bytes("docs/anggota_2/figures/fig5_supply_tapera_state_year_stale.png")
    if f4:
        add_picture_fit(s7, f4, 0.45, 1.48, 6.2, 4.25)
    if f5:
        add_picture_fit(s7, f5, 6.75, 1.48, 6.1, 4.25)

    gov_items = [
        ("Wajib Toggle Satuan", "Papua Pegunungan tertinggi % (91,76%), tapi Jawa Barat terbesar volume (4,53 Juta RT)."),
        ("Tapera Bukan Stok", "47,5% proyek stale (>12 bln) lintas 2020–2026; wajib filter is_stale & label status tercatat."),
        ("Temuan QA Teratasi", "Anti-fanout join (cegah +26.810 baris ganda) & mitigasi 461 proyek Kep. Riau via dim_geo."),
    ]
    for i, (gt, gb) in enumerate(gov_items):
        gx = 0.55 + i * 4.15
        add_rect(s7, gx, 5.9, 3.95, 1.05, C_BLUE_LIGHT, C_BLUE_BORDER, 0.9, rounded=True)
        add_text(s7, gx + 0.14, 5.98, 3.67, 0.28, gt, size=11.5, bold=True, color=C_NAVY)
        add_text(s7, gx + 0.14, 6.28, 3.67, 0.6, gb, size=10, color=C_MUTED)

    set_notes(
        s7,
        "Bagian Anggota 2: Tunjukkan kejelian analisis data kita — (1) toggle % vs Ribu RT agar prioritas "
        "kebijakan tidak bias populasi, (2) bukti visual kenapa Tapera bukan stok rumah, dan (3) dua temuan QA "
        "nyata (uji negatif NULL join fanout +26.810 baris & bug kode provinsi Kep. Riau yang berhasil dimitigasi).",
    )

    # =========================================================================
    # SLIDE 8: PEMODELAN ML IHPR & MLOPS (ANGGOTA 3)
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "07 · Predictive Analytics & MLOps", "Forecasting Indeks IHPR Multi-Horizon (h = 1, 2, 4) & Monitoring Drift", 8)

    ml1 = load_asset_bytes("data/ml/figures/fig1_mae_comparison_by_horizon.png")
    ml3 = load_asset_bytes("data/ml/figures/fig3_actual_vs_predicted.png")
    if ml1:
        add_picture_fit(s8, ml1, 0.45, 1.48, 6.15, 3.85)
    if ml3:
        add_picture_fit(s8, ml3, 6.72, 1.48, 6.15, 3.85)

    # Bottom 3 summary cards for ML
    ml_cards = [
        ("Champion & Split Jujur", "8 fitur bersih (17 kota × 4 tipe); time-based split & Expanding-Window CV → Ridge_a1 (h=1) & Ridge_a10 (h=2, h=4)."),
        ("Evaluasi vs Naive Baseline", "h=2 & h=4 unggul atas Naive pada MAE, RMSE, MAPE; h=1 unggul tipis pada RMSE (0,7810 vs 0,7877) — dilaporkan transparan."),
        ("MLOps & Prediction API", "Deteksi drift PSI/KS (drift_detected → keep_champion_no_new_vintage); FastAPI :8081 + adapter Azure Functions + 45 pytest PASS."),
    ]
    for i, (mt, mb) in enumerate(ml_cards):
        mx = 0.55 + i * 4.15
        add_rect(s8, mx, 5.5, 3.95, 1.42, C_SLATE_BG, C_SLATE_BORDER, 0.9, rounded=True)
        add_text(s8, mx + 0.14, 5.58, 3.67, 0.3, mt, size=11.5, bold=True, color=C_NAVY)
        add_text(s8, mx + 0.14, 5.9, 3.67, 0.94, mb, size=10.2, color=C_MUTED)

    set_notes(
        s8,
        "Bagian Anggota 3: Jelaskan alasan memilih panel Ridge dibanding deep learning (seri pendek 18 triwulan/kota), "
        "pentingnya time-based split agar tidak ada data leakage, evaluasi jujur terhadap baseline Naive Persistence, "
        "pemisahan observasi aktual vs simulasi pada drift monitoring, dan kesiapan adapter azure_prediction_api.",
    )

    # =========================================================================
    # SLIDE 9: DASHBOARD WEB & INTEGRASI 3 LAYANAN
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "08 · Frontend & Integrasi Sistem", "Dashboard Web Interaktif (5 Modul) & Uji Live 3 Layanan Bersamaan", 9)

    # Left: Frontend 5 Modules
    add_rect(s9, 0.6, 1.52, 6.05, 5.3, C_WHITE, C_BLUE_BORDER, 1.2, rounded=True)
    add_rect(s9, 0.6, 1.52, 6.05, 0.55, C_NAVY, C_NAVY, 1.0, rounded=True)
    add_text(s9, 0.8, 1.6, 5.65, 0.38, "Aplikasi Frontend (React 18 + TS + Vite 6 + Tailwind + Recharts)", size=13, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)

    add_bullets(
        s9,
        0.82,
        2.22,
        5.6,
        4.45,
        [
            ("1. Ringkasan Publik:", "4 KPI makro, tren Indeks Nasional (filter vintage & tipe), Top 8 kota."),
            ("2. Harga & Tren Regional:", "Grafik komposit Indeks + YoY/QoQ, badge anomali Samarinda & CF, scorecard 17 kota."),
            ("3. Kebijakan & Hunian:", "Matriks 4 Kuadran 38 Provinsi, toggle % vs Ribu RT, scatter daya beli, cari 514 kab/kota."),
            ("4. Supply Tapera:", "Stacked bar Segar vs Stale (38/38 prov.), drilldown live /supply, banner Non-Stok."),
            ("5. Prediksi Harga (Live ML):", "Multi-horizon h=1/2/4 vs Naive, alert Stale Origin, evaluasi champion & panel Drift."),
            ("6. Audit Governance Modal:", "124 PASS/4 WARN, 10 tabel, 13 karantina exceptions, pagar 6 KPI terlarang."),
        ],
        size=12.5,
        space_after=8,
    )

    # Right: Integration Results & CI/CD
    add_rect(s9, 6.88, 1.52, 5.85, 5.3, C_SLATE_BG, C_SLATE_BORDER, 1.2, rounded=True)
    add_rect(s9, 6.88, 1.52, 5.85, 0.55, C_EMERALD, C_EMERALD, 1.0, rounded=True)
    add_text(s9, 7.08, 1.6, 5.45, 0.38, "Hasil Uji Integrasi Live 3 Layanan & GitHub Actions CI", size=13, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)

    add_bullets(
        s9,
        7.1,
        2.22,
        5.4,
        3.15,
        [
            ("Dual Proxy Vite:", "/api-gold → :8080 & /api-predict → :8081 (bebas CORS lokal)."),
            ("Prediksi Live Bandung (3273):", "h=1: 111,51 · h=2: 111,73 · h=4: 112,15 (Ridge champion)."),
            ("Konsistensi Lintas-API:", "Gold API (111,28) == ML baseline_naive_index (111,28) cocok 100%."),
            ("Edge Case Terverifikasi:", "Palembang otomatis aktifkan banner Stale Origin (2026Q2); Kep. Riau 461 proyek."),
            ("CI/CD GitHub Actions (3 Job):", "pytest (45 PASS) · validate-gold (124 PASS) · frontend-build (0 error)."),
        ],
        size=12.5,
        space_after=8,
    )

    add_rect(s9, 7.12, 5.72, 5.38, 0.85, C_EMERALD_BG, C_EMERALD, 1.0, rounded=True)
    add_text(
        s9,
        7.25,
        5.82,
        5.12,
        0.65,
        "Uji Integrasi Live 3 Layanan: ALL PASS\nGold API (:8080) + ML API (:8081) + Frontend (:5173)",
        size=13,
        bold=True,
        color=C_EMERALD,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s9,
        "Bagian Anggota 2: Jelaskan bagaimana frontend tidak hanya menampilkan grafik statis, tapi benar-benar "
        "mengonsumsi kedua REST API secara live dengan graceful fallback, dan seluruh kualitas sistem dikawal "
        "otomatis oleh 3 job CI/CD di GitHub Actions.",
    )

    # =========================================================================
    # SLIDE 10: LIVE DEMO DASHBOARD
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10, C_NAVY_DARK)
    add_rect(s10, 0, 0, 13.333, 0.14, C_BLUE)

    add_text(s10, 0.8, 0.55, 11.7, 0.5, "LIVE DEMO APLIKASI — BRANCH MAIN (3 LAYANAN AKTIF)", size=13, bold=True, color=C_BLUE_BORDER)
    add_text(s10, 0.8, 1.05, 11.7, 0.7, "Demonstrasi Dashboard Interaktif IHMI", size=34, bold=True, color=C_WHITE)
    add_text(s10, 0.8, 1.82, 11.7, 0.4, "http://localhost:5173/  ·  Gold API: Live (:8080)  ·  ML API: Live (:8081)", size=15, color=RGBColor(0x6E, 0xE7, 0xB7))

    demo_steps = [
        ("1", "Ringkasan Publik", "Cek 2 badge hijau Live + ganti filter Vintage 2026Q3 ↔ 2025Q3"),
        ("2", "Harga & Tren 17 Kota", "Pilih SAMARINDA untuk melihat titik anomali rebase (⚠) & carried_forward"),
        ("3", "Kebijakan & Backlog", "Matriks 4 Kuadran 38 Provinsi + toggle Persen (%) ↔ Ribu RT"),
        ("4", "Supply Tapera", "Banner Non-Stok + pilih KEPULAUAN RIAU (461 proyek live)"),
        ("5", "Prediksi Harga (Live ML)", "Bandung (h=1/2/4 vs Naive + Drift) & Palembang (alert Stale Origin)"),
        ("6", "Audit Governance", "Buka modal tata kelola: 124 PASS, 13 exceptions, 6 KPI terlarang"),
    ]
    for i, (num, dtitle, ddesc) in enumerate(demo_steps):
        col = i % 3
        row = i // 3
        dx = 0.8 + col * 4.0
        dy = 2.65 + row * 2.05
        add_rect(s10, dx, dy, 3.72, 1.75, RGBColor(0x1E, 0x29, 0x3B), C_BLUE, 1.1, rounded=True)
        add_rect(s10, dx + 0.18, dy + 0.2, 0.45, 0.45, C_BLUE, None, 0, rounded=True)
        add_text(s10, dx + 0.18, dy + 0.2, 0.45, 0.45, num, size=14, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_text(s10, dx + 0.76, dy + 0.23, 2.8, 0.4, dtitle, size=14, bold=True, color=C_WHITE)
        add_text(s10, dx + 0.2, dy + 0.8, 3.35, 0.8, ddesc, size=11.5, color=RGBColor(0xCB, 0xD5, 0xE1))

    set_notes(
        s10,
        "Switch layar ke browser http://localhost:5173/ (pastikan berada di branch main dengan 3 terminal menyala). "
        "Ikuti 6 langkah singkat ini — total ~3 menit dan langsung membuktikan semua klaim analisis, QA, dan ML live.",
    )

    # =========================================================================
    # SLIDE 11: KESIMPULAN, LIMITASI & ROADMAP CLOUD
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "09 · Kesimpulan & Roadmap", "Capaian Terverifikasi, Limitasi Jujur, dan Langkah Lanjutan Azure", 11)

    # Left: Capaian Selesai
    add_rect(s11, 0.6, 1.55, 5.95, 5.25, C_EMERALD_BG, C_EMERALD, 1.2, rounded=True)
    add_rect(s11, 0.6, 1.55, 5.95, 0.55, C_EMERALD, C_EMERALD, 1.0, rounded=True)
    add_text(s11, 0.8, 1.63, 5.55, 0.38, "Capaian Terverifikasi (Selesai)", size=14, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s11,
        0.82,
        2.28,
        5.5,
        4.3,
        [
            ("Data Layer Medallion:", "33 sumber reproducible → 18 Silver Delta → 10 Gold Parquet (124 PASS / 0 FAIL)."),
            ("Infrastruktur Data Azure:", "ADLS Gen2 (5 container), Synapse Spark, Key Vault, dan ADF sudah ter-provision di France Central."),
            ("Analitik & Dashboard:", "25 KPI tervalidasi, 4 Kuadran Kebijakan, dan website 5 modul + Modal Governance."),
            ("ML & Integrasi Penuh:", "3 model champion (h=1,2,4), monitoring drift, 45 pytest PASS, & uji live 3 layanan ALL PASS."),
            ("Otomasi CI/CD:", "GitHub Actions aktif menjalankan pytest, validate-gold, dan frontend-build."),
        ],
        size=12.8,
        space_after=10,
    )

    # Right: Limitasi & Roadmap
    add_rect(s11, 6.8, 1.55, 5.93, 5.25, C_AMBER_BG, C_AMBER, 1.2, rounded=True)
    add_rect(s11, 6.8, 1.55, 5.93, 0.55, C_NAVY, C_NAVY, 1.0, rounded=True)
    add_text(s11, 7.0, 1.63, 5.53, 0.38, "Limitasi Jujur & Roadmap Lanjutan", size=14, bold=True, color=C_WHITE, valign=MSO_ANCHOR.MIDDLE)
    add_bullets(
        s11,
        7.02,
        2.28,
        5.48,
        4.3,
        [
            ("Deployment Layer Aplikasi Azure:", "Deploy Azure Functions (app-consumption & azure_prediction_api) + Azure Static Web Apps serta aktifkan CORS produksi."),
            ("Penutupan 4 Keputusan Governance:", "Tanda tangan final D1-f (dim_geo PK), D2 (backlog), D3/D3-g (supply), dan D4 (anomali Samarinda)."),
            ("Perbaikan QA Build Gold:", "Perbaiki province_code Kep. Riau ('14' → '21') di pipeline Gold (sudah dimitigasi di frontend)."),
            ("Retraining Terjadwal:", "Evaluasi retraining model champion saat vintage BI 2026Q4+ rilis karena status drift terdeteksi."),
            ("Batas Semantik:", "Output tetap berupa Indeks (2018=100), bukan nominal Rupiah per unit properti."),
        ],
        size=12.8,
        space_after=10,
    )
    set_notes(
        s11,
        "Sampaikan secara jujur dan matang mana yang sudah terverifikasi berjalan dan mana yang menjadi roadmap "
        "deployment produksi berikutnya. Kejujuran ilmiah soal limitasi (indeks vs rupiah, provisional D1-D4, "
        "dan status cloud apps) justru menjadi nilai tambah besar di mata penguji.",
    )

    # =========================================================================
    # SLIDE 12: TERIMA KASIH & Q&A
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12, C_NAVY_DARK)
    add_rect(s12, 0, 0, 0.35, 7.5, C_BLUE)

    add_text(s12, 1.0, 2.0, 11.3, 1.0, "Terima Kasih", size=44, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_text(
        s12,
        1.0,
        3.05,
        11.3,
        0.65,
        "Sesi Diskusi & Tanya Jawab — Indonesia Housing Market Intelligence (IHMI)",
        size=18,
        color=C_BLUE_BORDER,
        align=PP_ALIGN.CENTER,
    )
    add_rect(s12, 3.2, 4.1, 6.93, 1.65, RGBColor(0x1E, 0x29, 0x3B), C_BLUE, 1.0, rounded=True)
    add_text(
        s12,
        3.4,
        4.28,
        6.53,
        1.3,
        "Thufail Syarif Al Wafi (L0224038) · Data & Cloud Engineer\n"
        "Talitha Sukma Mahardika (L0224037) · Data Analyst & Frontend Developer\n"
        "Gloria Dana Praisylia (L0224043) · Data Scientist & Backend/ML Engineer\n\n"
        "S1 Sains Data · Universitas Sebelas Maret · 2026",
        size=13,
        color=RGBColor(0xE2, 0xE8, 0xF0),
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    set_notes(
        s12,
        "Bekal Q&A Cepat:\n"
        "1) Kenapa Indeks bukan Rupiah? Sumber resmi BI SHPR mempublikasikan indeks 2018=100; menghindari klaim harga fiktif.\n"
        "2) Kenapa Backlog 1 & 2 dipisah? Korelasinya berlawanan (+0,614 vs -0,491) -> beda solusi kebijakan.\n"
        "3) Kenapa Tapera bukan stok? 47,5% stale (>12 bln) lintas 78 bulan (is_stock_snapshot=False).\n"
        "4) Status Azure? ADLS Gen2, Synapse, Key Vault, ADF sudah provisioned di France Central; Functions & SWA siap deploy.",
    )

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PPTX)
    print(f"[OK] Presentasi PPTX berhasil dibuat: {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} KB, {len(prs.slides)} slide)")
    return OUT_PPTX


if __name__ == "__main__":
    build_presentation()
