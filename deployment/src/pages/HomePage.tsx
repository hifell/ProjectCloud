import { useMemo, useState } from 'react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ArrowRight, Building2, MapPin, TrendingUp } from 'lucide-react'
import type { DashboardBundle } from '../types/housing'
import {
  fmtDari100,
  fmtInt,
  fmtKeluarga,
  fmtNum,
  fmtPct,
  fmtPeriodIndo,
  fmtPeriodShort,
  PUBLIC_QUADRANT_META,
  titleCaseRegion,
} from '../utils/format'
import { HowToReadBox } from '../components/HowToReadBox'

interface Props {
  bundle: DashboardBundle
  onNavigateTab: (tab: 'home' | 'price' | 'region' | 'projects', provinceCode?: string) => void
}

function oneInN(pct: number | null | undefined): string {
  if (pct === null || pct === undefined || pct <= 0) return '—'
  const n = Math.round(100 / pct)
  return `1 dari ${n}`
}

export function HomePage({ bundle, onNavigateTab }: Props) {
  const provinces = useMemo(
    () =>
      [...bundle.indicators.policy_quadrants_38_provinces.province_policy_table].sort((a, b) =>
        a.geography_name.localeCompare(b.geography_name),
      ),
    [bundle],
  )

  const [selectedProvCode, setSelectedProvCode] = useState<string>('32')

  const selectedProv = useMemo(
    () => provinces.find((p) => p.geography_code === selectedProvCode) ?? provinces[0],
    [provinces, selectedProvCode],
  )

  const quadMeta = selectedProv
    ? PUBLIC_QUADRANT_META[selectedProv.policy_quadrant] ?? PUBLIC_QUADRANT_META.Q4_Relatif_Terkendali
    : PUBLIC_QUADRANT_META.Q4_Relatif_Terkendali

  const nationalTrend = useMemo(() => {
    const rows = bundle.fallback.price_index.filter(
      (r) => r.area === 'NASIONAL' && r.vintage === '2026Q3' && r.year >= 2022,
    )
    const byPeriod = new Map<
      string,
      { period: string; label: string; TOTAL?: number; KECIL?: number; MENENGAH?: number; BESAR?: number }
    >()
    for (const r of rows) {
      const entry = byPeriod.get(r.period) ?? {
        period: r.period,
        label: fmtPeriodShort(r.period),
      }
      entry[r.building_type] = r.index_value
      byPeriod.set(r.period, entry)
    }
    return [...byPeriod.values()].sort((a, b) => a.period.localeCompare(b.period))
  }, [bundle])

  const lastNat = nationalTrend[nationalTrend.length - 1]?.TOTAL ?? 111.02
  const prevYearNat =
    nationalTrend.length >= 5
      ? (nationalTrend[nationalTrend.length - 5]?.TOTAL ?? 109.9)
      : (nationalTrend[0]?.TOTAL ?? 109.9)
  const natYoYPct = ((lastNat - prevYearNat) / prevYearNat) * 100

  const b1Nat = bundle.fallback.backlog_national.find(
    (r) => r.observation_year === 2026 && r.backlog_type === 'backlog_1',
  )
  const b2Nat = bundle.fallback.backlog_national.find(
    (r) => r.observation_year === 2026 && r.backlog_type === 'backlog_2',
  )

  return (
    <div className="space-y-8 max-w-7xl mx-auto px-4 sm:px-6 py-4">
      
      {/* 1. HERO SECTION (Centered & Lega) */}
      <section className="text-center space-y-4 py-8 md:py-12">
        <div className="inline-flex items-center rounded-full bg-blue-50 px-4 py-1.5 text-xs font-bold tracking-wide text-blue-700 uppercase">
          Data Resmi 2026 · BI, BPS, BP Tapera
        </div>
        <h1 className="text-3xl md:text-5xl font-extrabold tracking-tight text-slate-900 max-w-3xl mx-auto leading-tight">
          Cek Harga Rumah &amp; Kondisi Hunian di Provinsimu
        </h1>
        <p className="text-base md:text-lg text-slate-600 max-w-2xl mx-auto">
          Pilih provinsi untuk melihat kebutuhan rumah, kelayakan hunian, dan proyek perumahan terbaru di seluruh Indonesia.
        </p>
      </section>

      {/* 2. KARTU UTAMA (Cek Provinsi) */}
      <section className="rounded-2xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-100 pb-6">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
              <MapPin className="h-6 w-6" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-slate-900">Cek Kondisi Provinsimu</h2>
              <p className="text-sm text-slate-500">Pilih dari 38 provinsi di Indonesia</p>
            </div>
          </div>
          <div className="w-full sm:w-auto">
            <label htmlFor="prov-select" className="sr-only">Pilih provinsi</label>
            <select
              id="prov-select"
              value={selectedProvCode}
              onChange={(e) => setSelectedProvCode(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-5 py-3 text-base font-semibold text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none sm:min-w-[280px] transition-all cursor-pointer"
            >
              {provinces.map((p) => (
                <option key={p.geography_code} value={p.geography_code}>
                  {titleCaseRegion(p.geography_name)}
                </option>
              ))}
            </select>
          </div>
        </div>

        {selectedProv && (
          <div className="mt-6 space-y-8">
            <p className="text-lg text-slate-700 leading-relaxed max-w-4xl">
              Di <strong className="text-blue-700 font-bold">{titleCaseRegion(selectedProv.geography_name)}</strong>, sekitar <strong className="text-blue-700 font-bold">{fmtDari100(selectedProv.b1_pct_2026)}</strong> belum memiliki rumah sendiri, dan <strong className="text-sky-700 font-bold">{fmtDari100(selectedProv.b2_pct_2026)}</strong> tinggal di rumah yang perlu diperbaiki.
            </p>

            {/* Grid Statistik */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="rounded-xl bg-slate-50 p-5 border border-slate-100">
                <div className="text-sm font-semibold text-slate-600 mb-1">Belum Punya Rumah</div>
                <div className="text-3xl font-extrabold text-blue-700">{fmtPct(selectedProv.b1_pct_2026, 1)}</div>
                <div className="text-sm text-slate-500 mt-1">{fmtKeluarga(selectedProv.b1_hh_k_2026)}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-5 border border-slate-100">
                <div className="text-sm font-semibold text-slate-600 mb-1">Rumah Belum Layak</div>
                <div className="text-3xl font-extrabold text-sky-700">{fmtPct(selectedProv.b2_pct_2026, 1)}</div>
                <div className="text-sm text-slate-500 mt-1">{fmtKeluarga(selectedProv.b2_hh_k_2026)}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-5 border border-slate-100">
                <div className="text-sm font-semibold text-slate-600 mb-1">Proyek Baru (≤1 thn)</div>
                <div className="text-3xl font-extrabold text-slate-900">{fmtInt(selectedProv.supply_fresh_projects)}</div>
                <div className="text-sm text-slate-500 mt-1">dari {fmtInt(selectedProv.supply_projects_recorded)} tercatat</div>
              </div>
            </div>

            <div className="flex flex-col sm:flex-row items-center justify-between gap-4 bg-blue-50/50 p-4 rounded-xl border border-blue-100">
              <p className="text-sm text-slate-700 font-medium">
                Status Daerah: <span className="font-bold text-blue-800">{quadMeta.title}</span>
              </p>
              <div className="flex flex-wrap gap-3 w-full sm:w-auto">
                <button
                  onClick={() => onNavigateTab('projects', selectedProv.geography_code)}
                  className="flex-1 sm:flex-none inline-flex justify-center items-center gap-2 rounded-lg bg-blue-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-blue-800 transition shadow-sm"
                >
                  Lihat Perumahan <ArrowRight className="h-4 w-4" />
                </button>
                <button
                  onClick={() => onNavigateTab('price')}
                  className="flex-1 sm:flex-none inline-flex justify-center items-center rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:border-blue-500 hover:text-blue-700 transition"
                >
                  Cek Harga
                </button>
              </div>
            </div>
          </div>
        )}
      </section>

      {/* 3. MENU PINTAS (Tiga Kartu Sejajar) */}
      <section className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <button
          onClick={() => onNavigateTab('price')}
          className="group flex flex-col items-center text-center gap-3 rounded-2xl bg-white p-6 border border-slate-200 shadow-sm hover:border-blue-400 hover:shadow-md transition-all"
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-blue-50 text-blue-600 group-hover:scale-110 transition-transform">
            <TrendingUp className="h-6 w-6" />
          </div>
          <div>
            <div className="text-lg font-bold text-slate-900 group-hover:text-blue-700">Cek Harga & Perkiraan</div>
            <p className="mt-1 text-sm text-slate-500">Simulasi harga rumah dan perbandingan 17 kota besar.</p>
          </div>
        </button>

        <button
          onClick={() => onNavigateTab('region')}
          className="group flex flex-col items-center text-center gap-3 rounded-2xl bg-white p-6 border border-slate-200 shadow-sm hover:border-sky-400 hover:shadow-md transition-all"
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-sky-50 text-sky-600 group-hover:scale-110 transition-transform">
            <MapPin className="h-6 w-6" />
          </div>
          <div>
            <div className="text-lg font-bold text-slate-900 group-hover:text-sky-700">Cek Kondisi Daerah</div>
            <p className="mt-1 text-sm text-slate-500">Kebutuhan rumah di 38 provinsi & 514 kabupaten/kota.</p>
          </div>
        </button>

        <button
          onClick={() => onNavigateTab('projects', selectedProv?.geography_code)}
          className="group flex flex-col items-center text-center gap-3 rounded-2xl bg-white p-6 border border-slate-200 shadow-sm hover:border-indigo-400 hover:shadow-md transition-all"
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-indigo-50 text-indigo-600 group-hover:scale-110 transition-transform">
            <Building2 className="h-6 w-6" />
          </div>
          <div>
            <div className="text-lg font-bold text-slate-900 group-hover:text-indigo-700">Cari Perumahan</div>
            <p className="mt-1 text-sm text-slate-500">Cari nama perumahan, pengembang, dan lokasi resmi Tapera.</p>
          </div>
        </button>
      </section>

      {/* 4. RINGKASAN NASIONAL (Angka Besar & Jelas) */}
      <section className="grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="flex flex-col items-center text-center rounded-2xl bg-white p-6 border border-slate-200 shadow-sm">
          <div className="text-sm font-bold text-blue-700 uppercase tracking-wide mb-2">Kenaikan Harga 1 Tahun</div>
          <div className="text-4xl font-extrabold text-slate-900 mb-1">{fmtPct(natYoYPct, 2, true)}</div>
          <p className="text-sm text-slate-500">Hingga {fmtPeriodIndo('2026Q3')} (YoY)</p>
        </div>

        <div className="flex flex-col items-center text-center rounded-2xl bg-white p-6 border border-slate-200 shadow-sm">
          <div className="text-sm font-bold text-sky-700 uppercase tracking-wide mb-2">Belum Punya Rumah</div>
          <div className="text-4xl font-extrabold text-slate-900 mb-1">{oneInN(b1Nat?.backlog_pct)}</div>
          <p className="text-sm text-slate-500">{fmtPct(b1Nat?.backlog_pct, 2)} · {fmtKeluarga(b1Nat?.backlog_households_thousand)}</p>
        </div>

        <div className="flex flex-col items-center text-center rounded-2xl bg-white p-6 border border-slate-200 shadow-sm">
          <div className="text-sm font-bold text-indigo-700 uppercase tracking-wide mb-2">Rumah Belum Layak</div>
          <div className="text-4xl font-extrabold text-slate-900 mb-1">{oneInN(b2Nat?.backlog_pct)}</div>
          <p className="text-sm text-slate-500">{fmtPct(b2Nat?.backlog_pct, 2)} · {fmtKeluarga(b2Nat?.backlog_households_thousand)}</p>
        </div>
      </section>

      {/* 5. CHART NASIONAL */}
      <section className="rounded-2xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Tren Harga Rumah Nasional (2022–2026)</h2>
            <p className="mt-1 text-sm text-slate-500">Indeks harga rumah baru berdasarkan tipe — Bank Indonesia.</p>
          </div>
          <button
            onClick={() => onNavigateTab('price')}
            className="inline-flex items-center gap-2 text-sm font-bold text-blue-700 hover:text-blue-800 transition"
          >
            Detail per kota <ArrowRight className="h-4 w-4" />
          </button>
        </div>

        <div className="h-[340px] w-full" role="img" aria-label="Grafik garis indeks harga rumah nasional">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={nationalTrend} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
              <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#64748B' }} interval={2} tickLine={false} axisLine={false} dy={10} />
              <YAxis domain={[(min: number) => Math.floor(min - 2), (max: number) => Math.ceil(max + 2)]} tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)', fontSize: '13px' }} formatter={(value: number, name: string) => [`Indeks ${fmtNum(value, 2)}`, name]} />
              <Legend wrapperStyle={{ fontSize: '13px', paddingTop: '20px' }} iconType="circle" />
              <Line type="monotone" dataKey="KECIL" name="Kecil" stroke="#0EA5E9" strokeWidth={3} dot={false} />
              <Line type="monotone" dataKey="MENENGAH" name="Menengah" stroke="#10B981" strokeWidth={3} dot={false} />
              <Line type="monotone" dataKey="TOTAL" name="Rata-rata" stroke="#1D4ED8" strokeWidth={3} dot={false} />
              <Line type="monotone" dataKey="BESAR" name="Besar" stroke="#F59E0B" strokeWidth={3} strokeDasharray="5 4" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Semakin tinggi posisi garis, semakin tinggi tingkat kenaikan harganya. Segmen <strong>Kecil</strong> dan <strong>Menengah</strong> mendominasi karena tingginya permintaan rumah keluarga biasa.
        </HowToReadBox>
      </section>

      {/* 6. TIGA FAKTA UTAMA */}
      <section className="space-y-4">
        <h2 className="text-xl font-bold text-slate-900 px-1">3 Fakta Utama</h2>
        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          <button onClick={() => onNavigateTab('price')} className="text-left rounded-2xl bg-white p-6 border border-slate-200 shadow-sm hover:border-blue-500 hover:shadow-md transition-all group">
            <div className="text-xs font-bold uppercase tracking-wide text-blue-700 mb-2">Harga Wilayah</div>
            <h3 className="text-lg font-bold text-slate-900 group-hover:text-blue-700 leading-snug mb-4">
              Pontianak, Pekanbaru & Medan naik lebih tinggi dari Surabaya
            </h3>
            <span className="inline-flex items-center gap-1 text-sm font-bold text-blue-700 group-hover:gap-2 transition-all">
              Bandingkan 17 kota <ArrowRight className="h-4 w-4" />
            </span>
          </button>

          <button onClick={() => onNavigateTab('region')} className="text-left rounded-2xl bg-white p-6 border border-slate-200 shadow-sm hover:border-sky-500 hover:shadow-md transition-all group">
            <div className="text-xs font-bold uppercase tracking-wide text-sky-700 mb-2">Kondisi Daerah</div>
            <h3 className="text-lg font-bold text-slate-900 group-hover:text-sky-700 leading-snug mb-4">
              Jakarta sulit beli rumah, Papua butuh perbaikan fisik
            </h3>
            <span className="inline-flex items-center gap-1 text-sm font-bold text-sky-700 group-hover:gap-2 transition-all">
              Jelajahi 38 provinsi <ArrowRight className="h-4 w-4" />
            </span>
          </button>

          <button onClick={() => onNavigateTab('projects')} className="text-left rounded-2xl bg-white p-6 border border-slate-200 shadow-sm hover:border-indigo-500 hover:shadow-md transition-all group">
            <div className="text-xs font-bold uppercase tracking-wide text-indigo-700 mb-2">Info Tapera</div>
            <h3 className="text-lg font-bold text-slate-900 group-hover:text-indigo-700 leading-snug mb-4">
              {fmtInt(bundle.supply.summary.fresh_projects)} proyek baru di 38 provinsi
            </h3>
            <span className="inline-flex items-center gap-1 text-sm font-bold text-indigo-700 group-hover:gap-2 transition-all">
              Cari perumahan <ArrowRight className="h-4 w-4" />
            </span>
          </button>
        </div>
      </section>

    </div>
  )
}