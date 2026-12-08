import { useEffect, useState } from 'react'
import { Building2, Home, Map, TrendingUp } from 'lucide-react'
import type { DashboardBundle } from './types/housing'
import {
  checkGoldApiHealth,
  checkPredictApiHealth,
  loadDashboardBundle,
} from './services/api'
import { HomePage } from './pages/HomePage'
import { PriceForecastPage } from './pages/PriceForecastPage'
import { RegionConditionPage } from './pages/RegionConditionPage'
import { ProjectsPage } from './pages/ProjectsPage'

type PublicTab = 'home' | 'price' | 'region' | 'projects'

const TABS: Array<{ id: PublicTab; label: string; icon: typeof Home }> = [
  { id: 'home', label: 'Home', icon: Home },
  { id: 'price', label: 'Harga & Perkiraan', icon: TrendingUp },
  { id: 'region', label: 'Kondisi Daerah', icon: Map },
  { id: 'projects', label: 'Cari Perumahan', icon: Building2 },
]

export function App() {
  const [bundle, setBundle] = useState<DashboardBundle | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<PublicTab>('home')
  const [jumpProvCode, setJumpProvCode] = useState<string | undefined>(undefined)
  const [goldOnline, setGoldOnline] = useState<boolean>(false)
  const [predictOnline, setPredictOnline] = useState<boolean>(false)
  const [techOpen, setTechOpen] = useState<boolean>(false)

  useEffect(() => {
    loadDashboardBundle()
      .then(setBundle)
      .catch((err) => setError(String(err)))

    checkGoldApiHealth().then((res) => setGoldOnline(res.online))
    checkPredictApiHealth().then((res) => setPredictOnline(res.online))
  }, [])

  const handleNavigateTab = (nextTab: PublicTab, provinceCode?: string) => {
    if (provinceCode) setJumpProvCode(provinceCode)
    setTab(nextTab)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] text-[#1E293B]">
      {/* Classic Flat Website Navbar: Title Left, Menu Links Right */}
      <header className="sticky top-0 z-30 border-b border-[#E2E8F0] bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-3.5 sm:px-6 md:flex-row md:items-center md:justify-between">
          <button
            onClick={() => handleNavigateTab('home')}
            className="flex items-center gap-2.5 text-left hover:opacity-85 transition"
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#2563EB] text-white">
              <Home className="h-5 w-5" />
            </div>
            <div>
              <div className="text-lg font-bold tracking-tight text-[#0F172A] leading-none">
                RumahData Indonesia
              </div>
              <div className="mt-1 text-xs text-[#64748B]">
                Informasi Harga &amp; Kondisi Perumahan
              </div>
            </div>
          </button>

          <nav className="grid grid-cols-2 gap-1.5 sm:flex sm:items-center sm:gap-1">
            {TABS.map((t) => {
              const Icon = t.icon
              const active = tab === t.id
              return (
                <button
                  key={t.id}
                  onClick={() => handleNavigateTab(t.id)}
                  className={`flex items-center justify-center sm:justify-start gap-1.5 rounded-lg px-3.5 py-2 text-sm font-semibold transition ${
                    active
                      ? 'bg-[#2563EB] text-white'
                      : 'text-[#475569] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{t.label}</span>
                </button>
              )
            })}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
        {error ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-6 text-sm text-rose-800">
            Gagal memuat data dashboard: {error}
          </div>
        ) : !bundle ? (
          <div className="flex h-64 items-center justify-center text-sm font-medium text-[#64748B]">
            Memuat data perumahan Indonesia...
          </div>
        ) : (
          <>
            {tab === 'home' && <HomePage bundle={bundle} onNavigateTab={handleNavigateTab} />}
            {tab === 'price' && (
              <PriceForecastPage
                bundle={bundle}
                goldOnline={goldOnline}
                predictOnline={predictOnline}
              />
            )}
            {tab === 'region' && <RegionConditionPage bundle={bundle} />}
            {tab === 'projects' && (
              <ProjectsPage
                bundle={bundle}
                goldOnline={goldOnline}
                initialProvinceCode={jumpProvCode}
              />
            )}
          </>
        )}
      </main>

      {/* Simple Footer */}
      <footer className="border-t border-[#E2E8F0] bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-5 text-sm text-[#64748B] sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <strong className="text-[#0F172A]">RumahData Indonesia</strong> (Platform IHMI, S1 Sains
            Data UNS, TCBA 2026)
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <span>Sumber resmi: Bank Indonesia, BPS, dan BP Tapera</span>
            <button
              type="button"
              onClick={() => setTechOpen(true)}
              className="font-semibold text-[#2563EB] hover:underline"
            >
              Metodologi &amp; Teknis
            </button>
          </div>
        </div>
      </footer>

      {techOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          onClick={() => setTechOpen(false)}
        >
          <div
            className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-lg border border-[#E2E8F0] bg-white p-6 text-[#1E293B]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[#E2E8F0] pb-3">
              <h2 className="text-lg font-bold text-[#0F172A]">
                Metodologi &amp; Informasi Teknis
              </h2>
              <button
                type="button"
                onClick={() => setTechOpen(false)}
                className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-1.5 text-sm font-semibold text-[#1E293B] hover:bg-[#EFF6FF]"
              >
                Tutup
              </button>
            </div>
            <div className="mt-4 space-y-3 text-sm leading-relaxed text-[#475569]">
              <p>
                <strong className="text-[#0F172A]">Arsitektur Data (Medallion Lakehouse):</strong>{' '}
                Data mentah dari Bank Indonesia (SHPR), BPS, dan BP Tapera diproses melalui Azure
                Data Factory dan Azure Synapse Spark (Bronze, Silver Delta Lake, hingga 10 tabel Gold
                Parquet tervalidasi 132 aturan).
              </p>
              <p>
                <strong className="text-[#0F172A]">Model Peramalan Harga (IHPR):</strong> Proyeksi
                menggunakan model regresi Ridge (horizon h=1, h=2, dan h=4 triwulan) yang dievaluasi
                dengan walk-forward cross-validation serta dipantau melalui Azure ML / MLflow.
              </p>
              <p>
                <strong className="text-[#0F172A]">Layanan API:</strong> Status saat ini:{' '}
                {goldOnline ? 'Gold Data API Live' : 'Snapshot Gold'} dan{' '}
                {predictOnline ? 'Prediction API Live' : 'Pratinjau Lokal'}.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
