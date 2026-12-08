import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Search } from 'lucide-react'
import type { DashboardBundle, SupplyProjectRow } from '../types/housing'
import { fetchSupplyProjectsDrilldown } from '../services/api'
import { fmtInt, fmtPct, titleCaseRegion } from '../utils/format'
import { HowToReadBox } from '../components/HowToReadBox'

function cleanDeveloperName(raw: string): string {
  if (!raw) return '—'
  let s = titleCaseRegion(raw)
  s = s.replace(/^Jo\s+/i, '')
  s = s.replace(/\bPt\.?\s*/gi, 'PT ')
  s = s.replace(/\bCv\.?\s*/gi, 'CV ')
  return s.replace(/\s+/g, ' ').trim()
}

function formatUpdatedMonth(stateAsOf: string): string {
  const m = /^(\d{4})-(\d{2})/.exec(stateAsOf || '')
  if (!m) return 'Baru diperbarui'
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
  const idx = Number(m[2]) - 1
  return `Diperbarui ${months[idx] ?? m[2]} ${m[1]}`
}

interface Props {
  bundle: DashboardBundle
  goldOnline: boolean
  initialProvinceCode?: string
}

const INITIAL_VISIBLE = 12
const LOAD_MORE_STEP = 12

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
  const [visibleCount, setVisibleCount] = useState<number>(INITIAL_VISIBLE)

  const [projects, setProjects] = useState<SupplyProjectRow[]>([])
  const [totalMatched, setTotalMatched] = useState<number>(0)
  const [loading, setLoading] = useState<boolean>(false)

  useEffect(() => {
    setVisibleCount(INITIAL_VISIBLE)
  }, [provinceCode, tipeRumah, onlyFresh, searchText])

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

  const filteredProjects = useMemo(() => {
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
    return arr
  }, [projects, onlyFresh, searchText])

  const visibleProjects = useMemo(
    () => filteredProjects.slice(0, visibleCount),
    [filteredProjects, visibleCount],
  )

  const top12Provinces = useMemo(
    () =>
      [...bundle.supply.by_province]
        .sort((a, b) => b.projects - a.projects)
        .slice(0, 12)
        .map((p) => {
          const fresh = p.fresh_projects
          const stale = p.stale_projects
          const staleRadius = stale > 0 ? ([0, 6, 6, 0] as [number, number, number, number]) : 0
          const freshRadius = stale === 0 ? ([0, 6, 6, 0] as [number, number, number, number]) : 0
          return {
            name: titleCaseRegion(p.province_name),
            segar: fresh,
            lama: stale,
            totalLabel: fmtInt(fresh + stale),
            staleRadius,
            freshRadius,
          }
        }),
    [bundle],
  )

  return (
    <div className="space-y-8 max-w-6xl mx-auto px-4 sm:px-6 py-6">
      
      {/* 1. HEADER */}
      <section className="border-b border-slate-200 pb-6">
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-slate-900 leading-tight">
          Cari Perumahan Tapera
        </h1>
        <p className="mt-2 text-base text-slate-600">
          Telusuri nama perumahan, pengembang, dan lokasi yang tercatat di 38 provinsi.
        </p>
      </section>

      {/* 2. FILTER CARD (Lega, Tanpa Garis Berlebih) */}
      <section className="rounded-2xl bg-white p-6 md:p-8 shadow-sm border border-slate-200 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
          <div className="md:col-span-4">
            <label htmlFor="prov-filter" className="mb-2 block text-sm font-semibold text-slate-700">
              Provinsi
            </label>
            <select
              id="prov-filter"
              value={provinceCode}
              onChange={(e) => setProvinceCode(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-4 py-3 text-sm font-medium text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none cursor-pointer transition-all"
            >
              <option value="ALL">Semua Provinsi (Indonesia)</option>
              {provinces.map((p) => (
                <option key={p.province_code} value={p.province_code}>
                  {titleCaseRegion(p.province_name)} ({fmtInt(p.projects)})
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-3">
            <label htmlFor="tipe-filter" className="mb-2 block text-sm font-semibold text-slate-700">
              Jenis Bangunan
            </label>
            <select
              id="tipe-filter"
              value={tipeRumah}
              onChange={(e) => setTipeRumah(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-4 py-3 text-sm font-medium text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none cursor-pointer transition-all"
            >
              <option value="ALL">Semua Jenis</option>
              <option value="TAPAK">Rumah Tapak</option>
              <option value="SUSUN">Rumah Susun</option>
            </select>
          </div>

          <div className="md:col-span-5">
            <label htmlFor="search-input" className="mb-2 block text-sm font-semibold text-slate-700">
              Kata Kunci Pencarian
            </label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400" />
              <input
                id="search-input"
                type="text"
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                placeholder="Nama perumahan / pengembang / daerah..."
                className="w-full rounded-lg border border-slate-300 bg-slate-50 py-3 pl-12 pr-4 text-sm text-slate-900 hover:border-blue-500 focus:border-blue-500 focus:bg-white focus:outline-none transition-all"
              />
            </div>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pt-4 border-t border-slate-100">
          <label className="inline-flex items-center gap-3 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={onlyFresh}
              onChange={(e) => setOnlyFresh(e.target.checked)}
              className="h-5 w-5 rounded border-slate-300 accent-blue-700 cursor-pointer"
            />
            <span className="text-sm font-medium text-slate-700">
              Hanya tampilkan Data Baru (≤ 12 bulan terakhir)
            </span>
          </label>

          <div className="text-sm text-slate-500 bg-slate-50 px-3 py-1.5 rounded-md">
            {selectedProvAgg ? (
              <>
                <strong className="text-slate-800">{titleCaseRegion(selectedProvAgg.province_name)}</strong>: <strong className="text-blue-700">{fmtInt(selectedProvAgg.fresh_projects)} baru</strong> dari {fmtInt(selectedProvAgg.projects)} ({fmtPct(selectedProvAgg.fresh_share_pct, 1)})
              </>
            ) : (
              <>Total cocok: {fmtInt(totalMatched)}</>
            )}
          </div>
        </div>
      </section>

      {/* 3. DAFTAR PROYEK (Bersih, List Menyamping, Tombol Load More) */}
      <section className="rounded-2xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="flex flex-wrap items-baseline justify-between gap-2 mb-6">
          <h2 className="text-xl font-bold text-slate-900">
            Hasil Pencarian{' '}
            <span className="text-sm font-normal text-slate-500">
              ({visibleProjects.length} dari {fmtInt(filteredProjects.length)} proyek)
            </span>
          </h2>
          {loading && <span className="text-sm font-bold text-blue-600 animate-pulse">Memuat...</span>}
        </div>

        {loading && projects.length === 0 ? (
          <div className="space-y-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-24 animate-pulse rounded-xl border border-slate-100 bg-slate-50" />
            ))}
          </div>
        ) : visibleProjects.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-12 text-center">
            <p className="text-base font-semibold text-slate-800">Tidak ada proyek yang cocok.</p>
            <p className="mt-1 text-sm text-slate-500">Coba hapus kata kunci atau matikan filter &ldquo;Data Baru&rdquo;.</p>
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {visibleProjects.map((p, idx) => (
              <div
                key={`${p.perumahan}-${p.kecamatan}-${idx}`}
                className="group flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 hover:border-blue-400 hover:shadow-sm transition-all"
              >
                {/* Info Utama */}
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1.5">
                    <h3 className="text-base font-bold text-slate-900 truncate">
                      {titleCaseRegion(p.perumahan)}
                    </h3>
                    <span
                      className={`inline-flex shrink-0 items-center rounded-md px-2 py-0.5 text-xs font-bold ${
                        !p.is_stale
                          ? 'bg-blue-50 text-blue-700 border border-blue-200'
                          : 'bg-slate-100 text-slate-600 border border-slate-200'
                      }`}
                    >
                      {!p.is_stale ? 'Data Baru' : 'Data Lama'}
                    </span>
                  </div>
                  
                  <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3 text-sm text-slate-600">
                    <span className="font-medium text-slate-800">
                      {cleanDeveloperName(p.pengembang)}
                    </span>
                    <span className="hidden sm:inline text-slate-300">•</span>
                    <span>
                      Kec. {titleCaseRegion(p.kecamatan)}, {titleCaseRegion(p.kabupaten)}
                    </span>
                  </div>
                </div>

                {/* Meta Kanan */}
                <div className="flex md:flex-col items-center md:items-end justify-between shrink-0 gap-2 border-t md:border-t-0 md:border-l border-slate-100 pt-3 md:pt-0 md:pl-5">
                  <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
                    {p.tipe_rumah === 'TAPAK' ? 'Rumah Tapak' : 'Rumah Susun'}
                  </span>
                  <span className="text-xs text-slate-500">
                    {formatUpdatedMonth(p.state_as_of)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Tombol Load More */}
        {visibleProjects.length < filteredProjects.length && (
          <div className="mt-8 flex justify-center">
            <button
              onClick={() => setVisibleCount((v) => v + LOAD_MORE_STEP)}
              className="rounded-lg border border-slate-300 bg-white px-8 py-3 text-sm font-bold text-slate-700 hover:border-blue-600 hover:bg-blue-50 hover:text-blue-700 transition-all shadow-sm"
            >
              Tampilkan Lebih Banyak ({filteredProjects.length - visibleProjects.length} tersisa)
            </button>
          </div>
        )}
      </section>

      {/* 4. GRAFIK 12 PROVINSI (Di Bawah sebagai Insight) */}
      <section className="rounded-2xl bg-white p-6 md:p-8 shadow-sm border border-slate-200">
        <div className="mb-6">
          <h2 className="text-xl font-bold text-slate-900">
            12 Provinsi dengan Proyek Tapera Terbanyak
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Perbandingan proyek yang diperbarui ≤1 tahun vs data lama.
          </p>
        </div>

        <div className="h-[400px] w-full" role="img" aria-label="Grafik batang 12 provinsi terbanyak">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={top12Provinces}
              layout="vertical"
              margin={{ top: 0, right: 60, left: 10, bottom: 0 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#E2E8F0" />
              <XAxis type="number" tick={{ fontSize: 12, fill: '#64748B' }} tickLine={false} axisLine={false} />
              <YAxis
                type="category"
                dataKey="name"
                width={150}
                tick={{ fontSize: 13, fill: '#1E293B', fontWeight: 600 }}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
                contentStyle={{ borderRadius: '8px', border: '1px solid #CBD5E1' }}
                formatter={(val: number, name: string) => [`${fmtInt(val)} proyek`, name]}
              />
              <Legend wrapperStyle={{ fontSize: '13px', paddingTop: '20px' }} iconType="circle" />
              <Bar dataKey="segar" name="Data Baru (≤1 tahun)" stackId="a" fill="#2563EB">
                {top12Provinces.map((entry, i) => (
                  <Cell key={`f-${i}`} radius={entry.freshRadius as any} />
                ))}
              </Bar>
              <Bar dataKey="lama" name="Data Lama" stackId="a" fill="#93C5FD">
                {top12Provinces.map((entry, i) => (
                  <Cell key={`s-${i}`} radius={entry.staleRadius as any} />
                ))}
                <LabelList
                  dataKey="totalLabel"
                  position="right"
                  style={{ fontSize: '12px', fontWeight: 700, fill: '#1E293B' }}
                />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <HowToReadBox>
          Batang <strong className="text-blue-800">biru tua</strong> = diperbarui ≤1 tahun;{' '}
          <strong className="text-blue-400">biru muda</strong> = data lama. Selalu cek langsung ke pengembang.
        </HowToReadBox>
      </section>

    </div>
  )
}