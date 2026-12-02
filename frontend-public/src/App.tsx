import { useEffect, useState } from 'react'
import {
  BookOpen,
  Building2,
  Compass,
  Home,
  Map,
  TrendingUp,
} from 'lucide-react'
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
import { GlossaryModal } from './components/GlossaryModal'

type PublicTab = 'home' | 'price' | 'region' | 'projects'

const TABS: Array<{ id: PublicTab; label: string; sub: string; icon: typeof Home }> = [
  { id: 'home', label: 'Ringkasan', sub: 'Gambaran umum', icon: Home },
  { id: 'price', label: 'Harga & Perkiraan', sub: 'Tren & ramalan AI', icon: TrendingUp },
  { id: 'region', label: 'Kondisi Daerah', sub: '38 prov & 514 kab/kota', icon: Map },
  { id: 'projects', label: 'Cari Perumahan', sub: 'Info proyek Tapera', icon: Building2 },
]

export function App() {
  const [bundle, setBundle] = useState<DashboardBundle | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab] = useState<PublicTab>('home')
  const [jumpProvCode, setJumpProvCode] = useState<string | undefined>(undefined)
  const [goldOnline, setGoldOnline] = useState<boolean>(false)
  const [predictOnline, setPredictOnline] = useState<boolean>(false)
  const [glossaryOpen, setGlossaryOpen] = useState<boolean>(false)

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
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/90 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <button
            onClick={() => handleNavigateTab('home')}
            className="flex items-center gap-3 text-left"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-950 text-white shadow-xs">
              <Compass className="h-5 w-5" />
            </div>
            <div>
              <div className="text-base font-extrabold tracking-tight text-blue-950 leading-none">
                RumahData Indonesia
              </div>
              <div className="mt-1 text-[11px] font-medium text-slate-500">
                Panduan Harga & Kondisi Perumahan untuk Masyarakat
              </div>
            </div>
          </button>

          <div className="flex items-center gap-2.5">
            <span
              className={`hidden sm:inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
                goldOnline && predictOnline
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                  : 'border-slate-200 bg-slate-50 text-slate-600'
              }`}
              title={`Gold API: ${goldOnline ? 'Live' : 'Snapshot'} · ML API: ${predictOnline ? 'Live' : 'Pratinjau'}`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  goldOnline && predictOnline ? 'bg-emerald-500' : 'bg-amber-400'
                }`}
              />
              {goldOnline && predictOnline ? 'Data & AI Live' : 'Mode Snapshot'}
            </span>

            <button
              onClick={() => setGlossaryOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-blue-200 bg-blue-50 px-3.5 py-2 text-xs font-bold text-blue-900 hover:bg-blue-100 transition"
            >
              <BookOpen className="h-4 w-4" />
              Kamus Istilah
            </button>
          </div>
        </div>

        {/* Clean 4-Tab Bar */}
        <div className="border-t border-slate-100 bg-slate-50/70">
          <nav className="mx-auto flex max-w-6xl gap-1 overflow-x-auto px-4 py-2 sm:px-6">
            {TABS.map((t) => {
              const Icon = t.icon
              const active = tab === t.id
              return (
                <button
                  key={t.id}
                  onClick={() => handleNavigateTab(t.id)}
                  className={`flex shrink-0 items-center gap-2 rounded-xl px-4 py-2 text-left transition ${
                    active
                      ? 'bg-blue-950 text-white shadow-xs'
                      : 'text-slate-600 hover:bg-white hover:text-slate-900'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <div>
                    <div className="text-xs font-bold leading-tight">{t.label}</div>
                    <div
                      className={`text-[10px] leading-tight ${
                        active ? 'text-blue-200' : 'text-slate-400'
                      }`}
                    >
                      {t.sub}
                    </div>
                  </div>
                </button>
              )
            })}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-8">
        {error ? (
          <div className="rounded-2xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-800">
            Gagal memuat data dashboard: {error}
          </div>
        ) : !bundle ? (
          <div className="flex h-64 items-center justify-center text-sm font-medium text-slate-500">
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
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <strong>RumahData Indonesia</strong> (Versi Publik · Platform IHMI — S1 Sains Data UNS,
            TCBA 2026)
          </div>
          <div>Sumber resmi: Bank Indonesia (SHPR), BPS (Susenas), & BP Tapera</div>
        </div>
      </footer>

      <GlossaryModal open={glossaryOpen} onClose={() => setGlossaryOpen(false)} />
    </div>
  )
}

export default App
