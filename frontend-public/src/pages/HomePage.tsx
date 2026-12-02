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
import {
  ArrowRight,
  Building2,
  Home,
  MapPin,
  Sparkles,
  TrendingUp,
  Wrench,
} from 'lucide-react'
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

export function HomePage({ bundle, onNavigateTab }: Props) {
  const provinces = useMemo(
    () =>
      [...bundle.indicators.policy_quadrants_38_provinces.province_policy_table].sort((a, b) =>
        a.geography_name.localeCompare(b.geography_name),
      ),
    [bundle],
  )

  const [selectedProvCode, setSelectedProvCode] = useState<string>('32') // Default Jawa Barat

  const selectedProv = useMemo(
    () => provinces.find((p) => p.geography_code === selectedProvCode) ?? provinces[0],
    [provinces, selectedProvCode],
  )

  const quadMeta = selectedProv
    ? PUBLIC_QUADRANT_META[selectedProv.policy_quadrant] ?? PUBLIC_QUADRANT_META.Q4_Relatif_Terkendali
    : PUBLIC_QUADRANT_META.Q4_Relatif_Terkendali

  // National 4-line chart data (TOTAL, KECIL, MENENGAH, BESAR) on vintage 2026Q3
  const nationalTrend = useMemo(() => {
    const rows = bundle.fallback.price_index.filter(
      (r) => r.area === 'NASIONAL' && r.vintage === '2026Q3',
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

  const firstNat = nationalTrend[0]?.TOTAL ?? 100.94
  const lastNat = nationalTrend[nationalTrend.length - 1]?.TOTAL ?? 111.02
  const natGrowthSince2019 = ((lastNat - firstNat) / firstNat) * 100

  const b1Nat = bundle.fallback.backlog_national.find(
    (r) => r.observation_year === 2026 && r.backlog_type === 'backlog_1',
  )
  const b2Nat = bundle.fallback.backlog_national.find(
    (r) => r.observation_year === 2026 && r.backlog_type === 'backlog_2',
  )

  return (
    <div className="space-y-8">
      {/* HERO: Cek Kondisi Daerahmu */}
      <section className="rounded-3xl bg-gradient-to-br from-blue-950 via-blue-900 to-indigo-900 p-6 md:p-8 text-white shadow-lg">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3.5 py-1 text-xs font-semibold text-blue-100">
            <Sparkles className="h-3.5 w-3.5" />
            Data Resmi Bank Indonesia, BPS & BP Tapera — Disajikan dalam Bahasa Sehari-hari
          </div>
          <h1 className="mt-3 text-2xl md:text-4xl font-extrabold tracking-tight leading-tight">
            Pahami Harga Rumah & Kondisi Hunian Indonesia dalam Hitungan Detik
          </h1>
          <p className="mt-2.5 text-sm md:text-base text-blue-100/90 leading-relaxed">
            Pilih provinsimu di bawah ini untuk langsung melihat gambaran kebutuhan rumah, kelayakan
            hunian, dan jumlah proyek perumahan yang baru diperbarui.
          </p>
        </div>

        {/* Interactive Quick Region Checker */}
        <div className="mt-6 rounded-2xl bg-white p-5 text-slate-900 shadow-md">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-slate-100 pb-4">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-50 text-blue-800">
                <MapPin className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900">Cek Rapor Hunian Provinsimu</h2>
                <p className="text-xs text-slate-500">
                  Pilih salah satu dari 38 provinsi di Indonesia
                </p>
              </div>
            </div>
            <select
              value={selectedProvCode}
              onChange={(e) => setSelectedProvCode(e.target.value)}
              className="rounded-xl border border-slate-300 bg-slate-50 px-4 py-2.5 text-sm font-semibold text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-100 sm:min-w-[260px]"
            >
              {provinces.map((p) => (
                <option key={p.geography_code} value={p.geography_code}>
                  {titleCaseRegion(p.geography_name)}
                </option>
              ))}
            </select>
          </div>

          {selectedProv && (
            <div className="mt-4 space-y-4">
              {/* Plain Indonesian sentence */}
              <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                <p className="text-sm md:text-base text-slate-700 leading-relaxed">
                  Di{' '}
                  <strong className="text-blue-950">
                    {titleCaseRegion(selectedProv.geography_name)}
                  </strong>
                  , sekitar{' '}
                  <strong className="text-blue-900">
                    {fmtDari100(selectedProv.b1_pct_2026)}
                  </strong>{' '}
                  ({fmtKeluarga(selectedProv.b1_hh_k_2026)}) belum memiliki rumah sendiri, dan{' '}
                  <strong className="text-amber-700">
                    {fmtDari100(selectedProv.b2_pct_2026)}
                  </strong>{' '}
                  ({fmtKeluarga(selectedProv.b2_hh_k_2026)}) masih tinggal di rumah yang perlu
                  diperbaiki agar layak huni.
                </p>
                <span
                  className={`inline-flex shrink-0 items-center self-start rounded-full border px-3 py-1 text-xs font-bold ${quadMeta.badgeClass}`}
                >
                  {quadMeta.title}
                </span>
              </div>

              {/* 3 quick regional tiles */}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-slate-200/80 bg-slate-50 p-3.5">
                  <div className="text-xs font-medium text-slate-500">Belum Punya Rumah Sendiri</div>
                  <div className="mt-1 flex items-baseline gap-2">
                    <span className="text-xl font-extrabold text-blue-950">
                      {fmtPct(selectedProv.b1_pct_2026, 1)}
                    </span>
                    <span className="text-xs text-slate-600">
                      ({fmtKeluarga(selectedProv.b1_hh_k_2026)})
                    </span>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200/80 bg-slate-50 p-3.5">
                  <div className="text-xs font-medium text-slate-500">Rumah Belum Layak Huni</div>
                  <div className="mt-1 flex items-baseline gap-2">
                    <span className="text-xl font-extrabold text-amber-700">
                      {fmtPct(selectedProv.b2_pct_2026, 1)}
                    </span>
                    <span className="text-xs text-slate-600">
                      ({fmtKeluarga(selectedProv.b2_hh_k_2026)})
                    </span>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200/80 bg-slate-50 p-3.5">
                  <div className="text-xs font-medium text-slate-500">
                    Proyek Tapera Baru (&le; 1 Thn)
                  </div>
                  <div className="mt-1 flex items-baseline gap-2">
                    <span className="text-xl font-extrabold text-emerald-700">
                      {fmtInt(selectedProv.supply_fresh_projects)}
                    </span>
                    <span className="text-xs text-slate-600">
                      dari {fmtInt(selectedProv.supply_projects_recorded)} tercatat
                    </span>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <p className="text-xs text-slate-500">
                  <strong>Saran fokus daerah ini:</strong> {quadMeta.actionHint}
                </p>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => onNavigateTab('projects', selectedProv.geography_code)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-blue-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800 transition"
                  >
                    Lihat Perumahan di {titleCaseRegion(selectedProv.geography_name)}
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                  <button
                    onClick={() => onNavigateTab('price')}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
                  >
                    Cek Harga & Prediksi
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* 3 BIG NATIONAL CARDS IN EVERYDAY LANGUAGE */}
      <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-blue-800">
              Harga Rumah Baru
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
              <TrendingUp className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-3 text-3xl font-extrabold text-slate-900">
            {fmtPct(natGrowthSince2019, 2, true)}
          </div>
          <p className="mt-1 text-xs font-medium text-slate-500">
            Kenaikan nasional sejak Awal 2019 hingga {fmtPeriodIndo('2026Q3')} (Indeks{' '}
            {fmtNum(lastNat, 2)}, patokan 2018 = 100)
          </p>
          <p className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-slate-600 leading-relaxed">
            <strong>Artinya:</strong> Rumah baru yang nilainya 100 di tahun 2018, sekarang setara{' '}
            <strong>{fmtNum(lastNat, 0)}</strong>. Rumah tipe kecil naik lebih cepat dari rumah mewah.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-800">
              Belum Punya Rumah
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700">
              <Home className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-3 text-3xl font-extrabold text-slate-900">1 dari 8 Keluarga</div>
          <p className="mt-1 text-xs font-medium text-slate-500">
            Tepatnya {fmtPct(b1Nat?.backlog_pct, 2)} atau sekitar{' '}
            {fmtKeluarga(b1Nat?.backlog_households_thousand)} di Indonesia (2026)
          </p>
          <p className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-slate-600 leading-relaxed">
            <strong>Artinya:</strong> Masih tinggal di kontrakan, kos/sewa, atau menumpang bersama
            orang tua/keluarga lain. Paling tinggi di kota besar.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-amber-800">
              Rumah Belum Layak
            </span>
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 text-amber-700">
              <Wrench className="h-5 w-5" />
            </div>
          </div>
          <div className="mt-3 text-3xl font-extrabold text-slate-900">1 dari 4 Keluarga</div>
          <p className="mt-1 text-xs font-medium text-slate-500">
            Tepatnya {fmtPct(b2Nat?.backlog_pct, 2)} atau sekitar{' '}
            {fmtKeluarga(b2Nat?.backlog_households_thousand)} di Indonesia (2026)
          </p>
          <p className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-slate-600 leading-relaxed">
            <strong>Artinya:</strong> Atap, dinding, lantai, luas ruang, air minum, atau sanitasi
            rumah belum memenuhi standar layak huni. <em>(Tidak digabung dengan angka kiri)</em>.
          </p>
        </div>
      </section>

      {/* CLEAN NATIONAL CHART */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 className="text-lg font-extrabold text-slate-900">
              Perjalanan Harga Rumah Baru di Indonesia (2019–2026)
            </h2>
            <p className="text-sm text-slate-600">
              Membandingkan kenaikan harga rumah <strong>Kecil</strong>, <strong>Menengah</strong>,
              dan <strong>Besar</strong> (patokan tahun 2018 = 100)
            </p>
          </div>
          <button
            onClick={() => onNavigateTab('price')}
            className="inline-flex items-center gap-1.5 self-start text-xs font-bold text-blue-800 hover:text-blue-600 transition"
          >
            Lihat detail per kota & prediksi AI
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-5 h-[320px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={nationalTrend} margin={{ top: 10, right: 16, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="label"
                tick={{ fontSize: 11, fill: '#64748b' }}
                interval={3}
                tickLine={false}
              />
              <YAxis
                domain={[99, 115]}
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickLine={false}
                axisLine={false}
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
              <Line
                type="monotone"
                dataKey="KECIL"
                name="Rumah Kecil (≤36)"
                stroke="#0284c7"
                strokeWidth={2.6}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="MENENGAH"
                name="Rumah Menengah (36–70)"
                stroke="#059669"
                strokeWidth={2.4}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="TOTAL"
                name="Rata-rata Nasional"
                stroke="#1e3a8a"
                strokeWidth={3}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="BESAR"
                name="Rumah Besar (>70)"
                stroke="#94a3b8"
                strokeWidth={2}
                strokeDasharray="5 4"
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Semakin tinggi posisi garis, semakin besar kenaikan harganya sejak tahun 2018. Terlihat
          garis <strong>Rumah Kecil</strong> dan <strong>Rumah Menengah</strong> berada paling atas —
          artinya kenaikan harga rumah paling terasa pada segmen rumah keluarga biasa, bukan rumah
          mewah.
        </HowToReadBox>
      </section>

      {/* 3 SIMPLE TAKEAWAY STORY CARDS */}
      <section className="space-y-3">
        <h2 className="text-lg font-extrabold text-slate-900">
          3 Fakta Menarik dari Data Perumahan Indonesia
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <button
            onClick={() => onNavigateTab('price')}
            className="text-left rounded-2xl border border-slate-200 bg-white p-5 hover:border-blue-300 hover:shadow-sm transition group"
          >
            <div className="text-xs font-bold text-blue-700">1 · KOTA LUAR JAWA MEMIMPIN</div>
            <h3 className="mt-1.5 text-base font-bold text-slate-900 group-hover:text-blue-900">
              Pontianak, Pekanbaru & Medan naik lebih tinggi dari Surabaya
            </h3>
            <p className="mt-2 text-xs text-slate-600 leading-relaxed">
              Kenaikan harga rumah baru tidak hanya terjadi di Jawa. Kota-kota besar di Kalimantan
              dan Sumatra justru mencatat indeks tertinggi pada akhir 2026.
            </p>
            <span className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-blue-800">
              Bandingkan 17 kota <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </button>

          <button
            onClick={() => onNavigateTab('region')}
            className="text-left rounded-2xl border border-slate-200 bg-white p-5 hover:border-blue-300 hover:shadow-sm transition group"
          >
            <div className="text-xs font-bold text-amber-700">2 · BEDA WILAYAH, BEDA MASALAH</div>
            <h3 className="mt-1.5 text-base font-bold text-slate-900 group-hover:text-blue-900">
              Jakarta susah beli rumah, Papua butuh perbaikan fisik rumah
            </h3>
            <p className="mt-2 text-xs text-slate-600 leading-relaxed">
              Daerah berpenghasilan tinggi cenderung punya masalah kepemilikan (mahal), sedangkan
              daerah tertinggal butuh perbaikan kualitas bangunan & sanitasi.
            </p>
            <span className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-blue-800">
              Jelajahi 38 provinsi <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </button>

          <button
            onClick={() => onNavigateTab('projects')}
            className="text-left rounded-2xl border border-slate-200 bg-white p-5 hover:border-blue-300 hover:shadow-sm transition group"
          >
            <div className="text-xs font-bold text-emerald-700">3 · INFO PERUMAHAN TAPERA</div>
            <h3 className="mt-1.5 text-base font-bold text-slate-900 group-hover:text-blue-900">
              {fmtInt(bundle.supply.summary.fresh_projects)} proyek baru diperbarui di 38 provinsi
            </h3>
            <p className="mt-2 text-xs text-slate-600 leading-relaxed">
              Dari {fmtInt(bundle.supply.summary.total_projects_recorded)} proyek tercatat,{' '}
              {fmtPct(bundle.supply.summary.fresh_share_pct, 1)} diperbarui dalam setahun terakhir.
              Kami memisahkan data baru & lama agar kamu tidak keliru.
            </p>
            <span className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-blue-800">
              Cari perumahan dekatmu <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </button>
        </div>
      </section>

      {/* Footer note */}
      <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500">
        <Building2 className="h-4 w-4 shrink-0 text-slate-400" />
        <span>
          Seluruh angka berasal dari lapisan data resmi proyek IHMI (Bank Indonesia SHPR 2019–2026,
          BPS Susenas 2024–2026, BP Tapera). Tidak ada data yang direkayasa.
        </span>
      </div>
    </div>
  )
}
