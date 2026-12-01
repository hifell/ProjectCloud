"""Bangun versi Artifact (HTML responsif) dari deck.html.

deck.html = sumber kanvas tetap 1280x720 untuk render PNG.
File hasil = halaman web responsif untuk Artifact: search-friendly, themable,
aman di phone, tanpa scroll horizontal.

Pemakaian:  python3 scripts/build_penyajian_artifact.py
Output:     docs/penyajian_anggota_1/penyajian.html
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DECK = ROOT / "docs/penyajian_anggota_1/deck.html"
OUT = ROOT / "docs/penyajian_anggota_1/penyajian.html"

CSS = """
:root{
  color-scheme: dark;
  --ground:#05090F; --bg:#0B1220; --bg-2:#0E1727; --panel:#16213A; --panel-2:#1B2942;
  --line:#253A5C; --line-soft:rgba(37,58,92,.6);
  --tx:#E8EEF7; --tx-dim:#93A4BE; --tx-mute:#64748B;
  --accent:#38BDF8; --accent-2:#22D3EE; --violet:#A78BFA;
  --ok:#34D399; --warn:#FBBF24; --bad:#F87171;
  --display:'Space Grotesk',system-ui,-apple-system,'Segoe UI',sans-serif;
  --body:'Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
  --mono:'JetBrains Mono',ui-monospace,'SF Mono',Menlo,Consolas,monospace;
}
*,*::before,*::after{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  background:var(--ground); color:var(--tx); font-family:var(--body);
  font-size:15px; line-height:1.6; -webkit-font-smoothing:antialiased;
  padding-left:max(16px,env(safe-area-inset-left,0px));
  padding-right:max(16px,env(safe-area-inset-right,0px));
  padding-block:0 48px;
}
body::before{content:'';position:fixed;inset:0 0 auto 0;height:env(safe-area-inset-top,0px);
  z-index:10;background:var(--ground)}
.wrap{max-width:1120px;margin:0 auto;padding-block:32px 0}

h1,h2,h3{font-family:var(--display);font-weight:700;letter-spacing:-.02em;text-wrap:balance}
h1{font-size:clamp(28px,5vw,44px);line-height:1.12;margin:0 0 16px}
h2{font-size:clamp(22px,3.4vw,30px);line-height:1.18;margin:0 0 14px}
h3{font-size:16px;margin:0 0 10px}
p{margin:0 0 14px}
a{color:var(--accent)}
code,.mono{font-family:var(--mono);font-variant-numeric:tabular-nums}
strong,b{font-weight:650;color:var(--tx)}

/* ---- masthead ---- */
.mast{padding-block:18px 34px;border-bottom:1px solid var(--line);margin-bottom:30px}
.eyebrow{font-family:var(--mono);font-size:11px;font-weight:600;letter-spacing:.16em;
  text-transform:uppercase;color:var(--accent);margin:0 0 12px}
.lead{color:var(--tx-dim);font-size:17px;max-width:64ch;margin:0 0 20px}
.mast-meta{font-family:var(--mono);font-size:11.5px;color:var(--tx-mute);margin:0}

/* ---- slide card ---- */
.slide{background:var(--bg);border:1px solid var(--line);border-radius:12px;
  padding:30px clamp(20px,3.4vw,40px) 26px;margin:0 0 26px;position:relative;overflow:hidden}
.slide::before{content:'';position:absolute;inset:0 0 auto 0;height:3px;
  background:linear-gradient(90deg,var(--accent),var(--accent-2) 45%,var(--violet))}
.slide .foot{margin-top:22px;padding-top:12px;border-top:1px solid var(--line);
  font-family:var(--mono);font-size:11px;color:var(--tx-mute);
  display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}

/* ---- metric tiles ---- */
.metrics{display:grid;gap:12px;margin:0 0 20px}
.m2{grid-template-columns:repeat(2,minmax(0,1fr))}
.m3{grid-template-columns:repeat(3,minmax(0,1fr))}
.m4{grid-template-columns:repeat(4,minmax(0,1fr))}
.card{background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:16px 18px;min-width:0}
.card .num{font-family:var(--display);font-size:30px;font-weight:700;line-height:1.05;letter-spacing:-.02em;
  font-variant-numeric:tabular-nums}
.card .lbl{font-size:12.5px;color:var(--tx-dim);margin-top:7px;line-height:1.4}
.card .src{font-family:var(--mono);font-size:10.5px;color:var(--tx-mute);margin-top:9px;
  word-break:break-all;line-height:1.35}
.g-accent .num{color:var(--accent)} .g-ok .num{color:var(--ok)}
.g-warn .num{color:var(--warn)} .g-violet .num{color:var(--violet)}
.kpi-strip{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0 0}
.kpi-strip .k{border:1px solid var(--line);background:var(--panel);border-radius:7px;padding:10px 14px}
.kpi-strip .k b{display:block;font-family:var(--display);font-size:19px;margin-bottom:4px;font-variant-numeric:tabular-nums}
.kpi-strip .k span{font-family:var(--mono);font-size:10px;color:var(--tx-mute);letter-spacing:.06em;text-transform:uppercase}

/* ---- tables ---- */
.tablewrap{overflow-x:auto;margin:0 0 18px;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:13px;min-width:420px}
th{text-align:left;font-family:var(--mono);font-size:10.5px;font-weight:600;letter-spacing:.08em;
  text-transform:uppercase;color:var(--tx-mute);padding:9px 11px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:9px 11px;border-bottom:1px solid var(--line-soft);color:var(--tx-dim);vertical-align:top}
tr:last-child td{border-bottom:none}
td.k{color:var(--tx);font-family:var(--mono);font-size:11.5px}
td.k.id{white-space:nowrap}
td.num{text-align:right;font-family:var(--mono);font-size:11.5px;color:var(--tx);font-variant-numeric:tabular-nums;white-space:nowrap}
.tag{display:inline-block;font-family:var(--mono);font-size:10px;font-weight:600;letter-spacing:.05em;
  padding:4px 8px;border-radius:4px;text-transform:uppercase;white-space:normal;line-height:1.35}
.tag.ok{background:rgba(52,211,153,.13);color:var(--ok)}
.tag.warn{background:rgba(251,191,36,.13);color:var(--warn)}
.tag.bad{background:rgba(248,113,113,.13);color:var(--bad)}
.tag.info{background:rgba(56,189,248,.13);color:var(--accent)}
.tag.mut{background:rgba(148,163,184,.12);color:var(--tx-dim)}
.pill{display:inline-block;font-family:var(--mono);font-size:10.5px;font-weight:600;letter-spacing:.06em;
  padding:5px 10px;border-radius:999px;border:1px solid var(--line);color:var(--tx-dim);background:var(--panel)}
.pill.ok{color:var(--ok);border-color:rgba(52,211,153,.45);background:rgba(52,211,153,.1)}
.pill.warn{color:var(--warn);border-color:rgba(251,191,36,.45);background:rgba(251,191,36,.1)}
.pill.info{color:var(--accent);border-color:rgba(56,189,248,.45);background:rgba(56,189,248,.1)}

/* ---- notes ---- */
.note{background:rgba(56,189,248,.06);border:1px solid rgba(56,189,248,.28);border-left:3px solid var(--accent);
  border-radius:6px;padding:13px 16px;font-size:13.5px;line-height:1.55;color:var(--tx-dim);margin:0 0 12px}
.note.warn{border-color:rgba(251,191,36,.3);border-left-color:var(--warn);background:rgba(251,191,36,.06)}
.note b{color:var(--tx)}
.hl{color:var(--accent);font-weight:600}
.hlb{color:var(--ok);font-weight:600}
.note-grid{display:grid;gap:12px;margin:0 0 18px}
.note-grid > *{margin:0}

/* ---- steps ---- */
.steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0 0 20px}
.step{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:13px 14px;min-width:0}
.step .n{font-family:var(--mono);font-size:10.5px;font-weight:700;color:var(--accent);margin-bottom:7px}
.step .t{font-size:12.5px;font-weight:600;line-height:1.35}
.step .d{font-size:11px;color:var(--tx-mute);margin-top:5px;line-height:1.4}

/* ---- two column ---- */
.cols2{display:grid;grid-template-columns:1fr;gap:22px;margin:0 0 18px;align-items:start}
.cols2 > *{min-width:0}

/* ---- chart ---- */
.chartbox{background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:16px 18px;min-width:0}
.chartbox h3{margin-bottom:12px}
.cwrap{position:relative;height:260px}

/* ---- lists ---- */
ul.clean{list-style:none;margin:0 0 14px;padding:0;display:flex;flex-direction:column;gap:9px}
ul.clean li{font-size:13.5px;line-height:1.5;color:var(--tx-dim);padding-left:19px;position:relative}
ul.clean li::before{content:'';position:absolute;left:0;top:8px;width:7px;height:7px;border-radius:2px;background:var(--accent)}
ul.clean li b{color:var(--tx)}

.foot-note{font-family:var(--mono);font-size:11.5px;color:var(--tx-mute);margin:0}

@media (min-width:760px){
  .cols2{grid-template-columns:1fr 1fr}
  .steps{grid-template-columns:repeat(6,minmax(0,1fr))}
  .m4{grid-template-columns:repeat(4,minmax(0,1fr))}
}
@media (min-width:960px){
  .m3{grid-template-columns:repeat(3,minmax(0,1fr))}
  .note-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
  .cols2.wide{grid-template-columns:1.15fr .85fr}
  .cwrap{height:300px}
}
@media (max-width:620px){
  body{font-size:14.5px}
  .m4,.m3,.m2{grid-template-columns:repeat(2,minmax(0,1fr))}
  .steps{grid-template-columns:repeat(2,minmax(0,1fr))}
  .cwrap{height:230px}
}
@media (max-width:420px){
  .m4,.m3,.m2{grid-template-columns:minmax(0,1fr)}
}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""


def extract(html: str, pattern: str) -> str:
    m = re.search(pattern, html, re.S)
    if not m:
        raise SystemExit(f"pola tidak ketemu: {pattern}")
    return m.group(1)


def main() -> int:
    src = DECK.read_text()

    slides = extract(src, r'<div class="deck" id="deck">(.*?)\n</div>\n<script>')
    script = extract(src, r'<script>\n(const AX=.*?)</script>')

    # Slide 1 (judul) dihapus: masthead artifact sudah jadi pembuka.
    # Deck PNG tetap 12 slide; artifact 11 slide + masthead.
    slides = re.sub(r'<!-- S1 TITLE -->.*?<!-- S2 PERAN -->', '<!-- S2 PERAN -->',
                    slides, flags=re.S)

    # kelas deck -> kelas artifact
    slides = slides.replace('class="slide compact"', 'class="slide"')
    slides = slides.replace('class="slide"', 'class="slide"')
    slides = re.sub(r'<div class="footer">(.*?)</div>', r'<div class="foot">\1</div>', slides, flags=re.S)
    # "grid2 m3" -> wrapper metrics/cols
    slides = slides.replace('class="grid2 m3"', 'class="metrics m3"')
    slides = slides.replace('class="grid2"', 'class="cols2"')
    slides = slides.replace('class="two-col"', 'class="cols2 wide"')
    # panel chart fixed height
    slides = slides.replace('style="flex:0 0 240px"', 'style="margin-bottom:14px"')
    slides = slides.replace('style="flex:1"', '')
    slides = slides.replace('style="flex:0 0 auto"', '')
    slides = slides.replace('style="margin-top:18px;flex:0 0 auto"', 'style="margin-top:18px"')
    slides = slides.replace('style="margin-top:16px;flex:0 0 auto"', 'style="margin-top:16px"')
    slides = slides.replace('style="margin-top:20px;flex:0 0 auto"', 'style="margin-top:20px"')
    slides = slides.replace('style="margin-top:22px;flex:0 0 auto"', 'style="margin-top:22px"')
    slides = slides.replace('style="margin-top:18px;flex:0 0 auto;align-items:start"', 'style="align-items:start"')
    slides = slides.replace('class="chartbox" style="flex:1"', 'class="chartbox"')
    slides = slides.replace('style="display:flex;flex-direction:column;gap:14px;min-height:0"',
                            'style="display:flex;flex-direction:column;gap:12px"')
    slides = slides.replace('style="display:flex;flex-direction:column;gap:13px;min-height:0"',
                            'style="display:flex;flex-direction:column;gap:12px"')
    slides = slides.replace('style="display:flex;flex-direction:column;gap:12px;min-height:0"',
                            'style="display:flex;flex-direction:column;gap:12px"')
    slides = slides.replace('style="display:flex;flex-direction:column;gap:13px"',
                            'style="display:flex;flex-direction:column;gap:12px"')
    slides = slides.replace('style="flex:1;display:flex;flex-direction:column;justify-content:center"',
                            'style="display:flex;flex-direction:column;justify-content:center"')
    slides = slides.replace('style="margin-top:28px;flex:0 0 auto;align-items:start"', 'style="align-items:start"')
    slides = slides.replace('style="margin-top:26px"', 'style="margin-top:22px"')
    slides = slides.replace('style="margin-top:20px"', 'style="margin-top:18px"')
    slides = slides.replace('style="margin-top:22px"', 'style="margin-top:18px"')
    slides = slides.replace('style="margin-top:18px"', 'style="margin-top:16px"')
    slides = slides.replace('style="margin-top:16px"', 'style="margin-top:14px"')
    slides = slides.replace('style="margin-top:14px"', 'style="margin-top:12px"')
    slides = slides.replace('class="sub"', 'class="foot-note"')
    slides = slides.replace('class="kpi-strip"', 'class="kpi-strip"')

    # Sel ID keputusan (D1-f, D2, D3/D3-g, D4) jangan wrap di layar sempit
    slides = re.sub(r'<td class="k">(D[0-9][^<]{0,8})</td>',
                    r'<td class="k id">\1</td>', slides)

    # Penomoran footer: deck 13 slide -> artifact 12 slide (S1 dibuang).
    # Mapping eksplisit supaya tidak bentrok saat nomor sama muncul di dua slide.
    footer_map = {
        "02 / 12": "01 / 12", "03 / 12": "02 / 12", "04 / 12": "03 / 12",
        "05 / 12": "04 / 12", "06 / 12": "05 / 12", "07 / 12": "06 / 12",
        "08 / 12": "07 / 12", "08b / 12": "08 / 12", "09 / 12": "09 / 12",
        "10 / 12": "10 / 12", "11 / 12": "11 / 12", "12 / 12": "12 / 12",
    }
    for src_label, dst_label in footer_map.items():
        slides = slides.replace(f"<span>{src_label}</span>", f"\x00{dst_label}\x00")
    slides = slides.replace("\x00", "")

    html = f"""<title>Penyajian Hasil Anggota 1</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>{CSS}</style>

<div class="wrap">
  <header class="mast">
    <p class="eyebrow">ProjectCloud · Housing Market Intelligence</p>
    <h1>Penyajian Hasil Anggota 1</h1>
    <p class="lead">Data Engineering &amp; Cloud Engineer. Bronze, Silver, dan Gold dibangun
      dan diverifikasi di repo lokal, lalu dipindahkan ke Azure sebagai <b>port</b> — script
      Python yang sama, lokasi folder data yang berubah. Semua angka di halaman ini punya
      file sumber yang bisa diperiksa.</p>
    <div class="kpi-strip">
      <div class="k"><b>348.117</b><span>baris Silver</span></div>
      <div class="k"><b>49.394</b><span>baris Gold</span></div>
      <div class="k"><b>128 / 0</b><span>uji kontrak · gagal</span></div>
      <div class="k"><b>45</b><span>pytest passed</span></div>
      <div class="k"><b>5</b><span>resource Azure live</span></div>
    </div>
    <p class="mast-meta" style="margin-top:22px">Repository hifell/ProjectCloud · bukti dikumpulkan 1 Desember 2026</p>
  </header>

{slides}
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
{script}
</script>
"""
    OUT.write_text(html)
    print(f"[OK] {OUT.relative_to(ROOT)} — {len(html):,} byte")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
