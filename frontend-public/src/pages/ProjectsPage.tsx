import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Building2, CheckCircle2, Clock, Info, MapPin, Search } from 'lucide-react'
import type { DashboardBundle, SupplyProjectRow } from '../types/housing'
import { fetchSupplyProjectsDrilldown } from '../services/api'
import { fmtInt, fmtPct, titleCaseRegion } from '../utils/format'
import { HowToReadBox } from '../components/HowToReadBox'

interface Props {
  bundle: DashboardBundle
  goldOnline: boolean
  initialProvinceCode?: string
}

export function ProjectsPage({ bundle, goldOnline, initialProvinceCode }: Props) {
  const provinces = useMemo(
    () =>
      [...bundle.supply.by_province].sort((a, b) =>
        a.province_name.localeCompare(b.province_name),
      ),
    [bundle],
  )

  const [provinceCode, setProvinceCode] = useState<string>(initialProvinceCode || '32')
  const [tipeRumah, setTipeRumah] = useState<string>('ALL')
  const [onlyFresh, setOnlyFresh] = useState<boolean>(true)
  const [searchText, setSearchText] = useState<string>('')

  const [projects, setProjects] = useState<SupplyProjectRow[]>([])
  const [totalMatched, setTotalMatched] = useState<number>(0)
  const [source, setSource] = useState<'live_api' | 'gold_snapshot'>('gold_snapshot')
  const [loading, setLoading] = useState<boolean>(false)

  useEffect(() => {
    if (initialProvinceCode) {
      setProvinceCode(initialProvinceCode)
    }
  }, [initialProvinceCode])

  useEffect(() => {
    let active = true
    setLoading(true)
    fetchSupplyProjectsDrilldown({
      provinceCode,
      tipeRumah,
      goldOnline,
      bundle,
    })
      .then((res) => {
        if (!active) return
        setProjects(res.rows)
        setTotalMatched(res.totalMatched)
        setSource(res.source)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [provinceCode, tipeRumah, goldOnline, bundle])

  const selectedProvAgg = useMemo(
    () => provinces.find((p) => p.province_code === provinceCode),
    [provinces, provinceCode],
  )

  const visibleProjects = useMemo(() => {
    let arr = projects
    if (onlyFresh) {
      arr = arr.filter((p) => !p.is_stale)
    }
    const q = searchText.trim().toLowerCase()
    if (q) {
      arr = arr.filter(
        (p) =>
          p.perumahan.toLowerCase().includes(q) ||
          p.pengembang.toLowerCase().includes(q) ||
          p.kabupaten.toLowerCase().includes(q) ||
          p.kecamatan.toLowerCase().includes(q),
      )
    }
    return arr.slice(0, 36)
  }, [projects, onlyFresh, searchText])

  const top12Provinces = useMemo(
    () =>
      [...bundle.supply.by_province]
        .sort((a, b) => b.projects - a.projects)
        .slice(0, 12)
        .map((p) => ({
          name: titleCaseRegion(p.province_name),
          segar: p.fresh_projects,
          lama: p.stale_projects,
        })),
    [bundle],
  )

  return (
    <div className="space-y-6">
      {/* Header & Honest Notice */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs space-y-4">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">
            Cari Info Proyek Perumahan Tapera di Daerahmu
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Telusuri nama perumahan, pengembang, dan lokasi yang tercatat di sistem BP Tapera pada
            38 provinsi di Indonesia.
          </p>
        </div>

        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-950 leading-relaxed">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <strong>Catatan Penting Sebelum Memilih:</strong> Daftar ini adalah{' '}
            <strong>status proyek yang pernah tercatat</strong> di sistem Tapera,{' '}
            <strong>bukan jaminan stok unit siap beli hari ini</strong>. Sebanyak{' '}
            <strong>{fmtPct(100 - bundle.supply.summary.fresh_share_pct, 1)}</strong> proyek
            datanya sudah lebih dari 1 tahun tidak diperbarui. Karena itu, kami aktifkan filter{' '}
            <strong>&ldquo;Hanya Data Baru (&le; 1 Tahun)&rdquo;</strong> secara otomatis agar
            pencarianmu lebih relevan.
          </div>
        </div>

        {/* Friendly Search & Filter Controls */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12 pt-1">
          <div className="md:col-span-4">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">
              Provinsi
            </label>
            <select
              value={provinceCode}
              onChange={(e) => setProvinceCode(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
            >
              <option value="ALL">Semua Provinsi (Indonesia)</option>
              {provinces.map((p) => (
                <option key={p.province_code} value={p.province_code}>
                  {titleCaseRegion(p.province_name)} ({fmtInt(p.projects)} proyek)
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-3">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">
              Jenis Bangunan
            </label>
            <select
              value={tipeRumah}
              onChange={(e) => setTipeRumah(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm font-semibold text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
            >
              <option value="ALL">Semua Jenis</option>
              <option value="TAPAK">Rumah Tapak</option>
              <option value="SUSUN">Rumah Susun / Apartemen</option>
            </select>
          </div>

          <div className="md:col-span-5">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">
              Cari Nama Perumahan / Kecamatan / Pengembang
            </label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                placeholder="Ketik nama perumahan atau daerah..."
                className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2.5 pl-10 pr-4 text-sm focus:border-blue-600 focus:bg-white focus:outline-none"
              />
            </div>
          </div>
        </div>

        {/* Freshness Toggle + Summary Row */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <label className="inline-flex items-center gap-2.5 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={onlyFresh}
              onChange={(e) => setOnlyFresh(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-emerald-700 accent-emerald-700"
            />
            <span className="text-sm font-semibold text-slate-800">
              Hanya tampilkan proyek dengan Data Baru (&le; 12 bulan terakhir)
            </span>
          </label>

          <div className="text-xs text-slate-500">
            {selectedProvAgg ? (
              <>
                Di <strong>{titleCaseRegion(selectedProvAgg.province_name)}</strong>:{' '}
                <strong className="text-emerald-700">
                  {fmtInt(selectedProvAgg.fresh_projects)} data baru
                </strong>{' '}
                dari {fmtInt(selectedProvAgg.projects)} tercatat (
                {fmtPct(selectedProvAgg.fresh_share_pct, 1)})
              </>
            ) : (
              <>Total cocok di database: {fmtInt(totalMatched)} proyek</>
            )}{' '}
            ·{' '}
            <span className="font-semibold text-blue-800">
              {source === 'live_api' ? 'Live Gold API' : 'Snapshot Data'}
            </span>
          </div>
        </div>
      </section>

      {/* Friendly Project Card Grid */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-extrabold text-slate-900">
            Daftar Proyek Perumahan ({visibleProjects.length} ditampilkan)
          </h2>
          {loading && (
            <span className="text-xs font-medium text-blue-700 animate-pulse">
              Mengambil data live...
            </span>
          )}
        </div>

        {visibleProjects.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center">
            <p className="text-sm font-semibold text-slate-700">
              Tidak ada proyek yang cocok dengan filter saat ini.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Coba hapus kata kunci pencarian atau matikan sementara centang &ldquo;Hanya Data
              Baru&rdquo; untuk melihat seluruh proyek tercatat di provinsi ini.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {visibleProjects.map((p, idx) => (
              <div
                key={`${p.perumahan}-${p.kecamatan}-${idx}`}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs hover:border-blue-300 transition flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="text-sm font-extrabold text-slate-900 leading-snug">
                      {titleCaseRegion(p.perumahan)}
                    </h3>
                    <span
                      className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                        !p.is_stale
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : 'bg-slate-100 text-slate-600 border border-slate-200'
                      }`}
                    >
                      {!p.is_stale ? (
                        <>
                          <CheckCircle2 className="h-3 w-3" /> Data Baru
                        </>
                      ) : (
                        <>
                          <Clock className="h-3 w-3" /> Data Lama
                        </>
                      )}
                    </span>
                  </div>

                  <div className="mt-2 flex items-start gap-1.5 text-xs text-slate-600">
                    <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                    <span>
                      Kec. {titleCaseRegion(p.kecamatan)}, {titleCaseRegion(p.kabupaten)},{' '}
                      {titleCaseRegion(p.provinsi)}
                    </span>
                  </div>

                  <div className="mt-1.5 flex items-start gap-1.5 text-xs text-slate-600">
                    <Building2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                    <span>{titleCaseRegion(p.pengembang)}</span>
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-[11px] text-slate-500">
                  <span className="rounded-md bg-blue-50 px-2 py-0.5 font-semibold text-blue-900">
                    {p.tipe_rumah === 'TAPAK' ? 'Rumah Tapak' : 'Rumah Susun'}
                  </span>
                  <span>
                    Update: {p.state_as_of} ({Math.round(p.age_months)} bln lalu)
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Stacked Bar: Top 12 Provinsi Fresh vs Stale */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="text-base font-extrabold text-slate-900">
          12 Provinsi dengan Proyek Tapera Terbanyak (Data Baru vs Data Lama)
        </h2>
        <p className="text-xs text-slate-600">
          Memperlihatkan seberapa banyak proyek yang masih rutin diperbarui dibandingkan data lama.
        </p>

        <div className="mt-4 h-[340px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={top12Provinces}
              layout="vertical"
              margin={{ top: 4, right: 24, left: 10, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 11, fill: '#64748b' }} />
              <YAxis
                type="category"
                dataKey="name"
                width={145}
                tick={{ fontSize: 11.5, fill: '#334155', fontWeight: 600 }}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: '12px',
                  border: '1px solid #cbd5e1',
                  fontSize: '12px',
                }}
                formatter={(val: number, name: string) => [`${fmtInt(val)} proyek`, name]}
              />
              <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '8px' }} />
              <Bar
                dataKey="segar"
                name="Data Baru (≤ 1 Tahun)"
                stackId="a"
                fill="#059669"
                radius={[0, 0, 0, 0]}
              />
              <Bar
                dataKey="lama"
                name="Data Lama (> 1 Tahun)"
                stackId="a"
                fill="#cbd5e1"
                radius={[0, 6, 6, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Bagian batang berwarna <strong>hijau</strong> menunjukkan proyek yang datanya diperbarui
          dalam 12 bulan terakhir. Bagian <strong>abu-abu</strong> adalah catatan lama — selalu cek
          langsung ke pengembang sebelum mengambil keputusan.
        </HowToReadBox>
      </section>
    </div>
  )
}
