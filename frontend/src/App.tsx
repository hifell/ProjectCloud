import { useEffect, useState } from 'react'
import {
  LayoutDashboard,
  TrendingUp,
  MapPin,
  Building2,
  Sparkles,
  ShieldCheck,
  Radio,
  Database,
  Menu,
  X,
} from 'lucide-react'
import type { DashboardBundle, TabId } from './types/housing'
import {
  checkGoldApiHealth,
  checkPredictApiHealth,
  getApiConfigInfo,
  loadDashboardBundle,
} from './services/api'
import { OverviewPage } from './pages/OverviewPage'
import { MarketPage } from './pages/MarketPage'
import { PolicyPage } from './pages/PolicyPage'
import { SupplyPage } from './pages/SupplyPage'
import { PredictPage } from './pages/PredictPage'
import { GovernanceModal } from './components/GovernanceModal'
import { ProvenanceFooter } from './components/ProvenanceFooter'

const NAV_ITEMS: Array<{ id: TabId; label: string; subtitle: string; icon: typeof LayoutDashboard }> =
  [
    {
      id: 'overview',
      label: 'Ringkasan Publik',
      subtitle: 'KPI Makro & Nasional',
      icon: LayoutDashboard,
    },
    {
      id: 'market',
      label: 'Harga & Tren Regional',
      subtitle: '17 Kota BI · YoY/QoQ',
      icon: TrendingUp,
    },
    {
      id: 'policy',
      label: 'Kebijakan & Hunian',
      subtitle: 'Backlog 1/2 · Kondisi · BPS',
      icon: MapPin,
    },
    {
      id: 'supply',
      label: 'Supply Tapera',
      subtitle: '34.470 Proyek Tercatat',
      icon: Building2,
    },
    {
      id: 'predict',
      label: 'Prediksi Harga',
      subtitle: 'Integrasi ML Anggota 3',
      icon: Sparkles,
    },
  ]

export function App() {
  const [activeTab, setActiveTab] = useState<TabId>('overview')
  const [bundle, setBundle] = useState<DashboardBundle | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [goldOnline, setGoldOnline] = useState<boolean>(false)
  const [predictOnline, setPredictOnline] = useState<boolean>(false)
  const [governanceOpen, setGovernanceOpen] = useState<boolean>(false)
  const [mobileNavOpen, setMobileNavOpen] = useState<boolean>(false)

  const apiInfo = getApiConfigInfo()

  useEffect(() => {
    let active = true
    Promise.all([loadDashboardBundle(), checkGoldApiHealth(), checkPredictApiHealth()])
      .then(([loadedBundle, goldHealth, predHealth]) => {
        if (!active) return
        setBundle(loadedBundle)
        setGoldOnline(goldHealth.online)
        setPredictOnline(predHealth.online)
      })
      .catch((err) => {
        if (!active) return
        setError(err instanceof Error ? err.message : 'Gagal memuat data dashboard')
      })
    return () => {
      active = false
    }
  }, [])

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6 bg-slate-50">
        <div className="bg-white border border-rose-200 rounded-2xl p-6 max-w-md text-center space-y-2 shadow-sm">
          <h1 className="text-lg font-bold text-rose-700">Gagal Memuat Dashboard</h1>
          <p className="text-sm text-slate-600">{error}</p>
        </div>
      </div>
    )
  }

  if (!bundle) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="w-9 h-9 rounded-full border-3 border-indigo-600 border-t-transparent animate-spin" />
          <p className="text-sm font-medium text-slate-600">
            Memuat Indonesia Housing Market Intelligence...
          </p>
        </div>
      </div>
    )
  }

  const currentNav = NAV_ITEMS.find((n) => n.id === activeTab)!

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col w-68 bg-slate-900 text-slate-100 shrink-0 sticky top-0 h-screen">
        <div className="px-5 py-5 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-indigo-500 flex items-center justify-center font-extrabold text-white shadow-md shadow-indigo-500/30">
              IH
            </div>
            <div>
              <div className="font-bold text-sm tracking-tight leading-tight">IHMI Platform</div>
              <div className="text-[11px] text-slate-400">Housing Market Intelligence</div>
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const active = activeTab === item.id
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-left transition-all cursor-pointer ${
                  active
                    ? 'bg-indigo-600 text-white shadow-sm shadow-indigo-900/50'
                    : 'text-slate-300 hover:bg-slate-800/80 hover:text-white'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-white' : 'text-slate-400'}`} />
                <div className="min-w-0">
                  <div className="text-xs font-semibold truncate">{item.label}</div>
                  <div
                    className={`text-[10px] truncate ${
                      active ? 'text-indigo-100' : 'text-slate-500'
                    }`}
                  >
                    {item.subtitle}
                  </div>
                </div>
              </button>
            )
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 space-y-2.5">
          <button
            onClick={() => setGovernanceOpen(true)}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition-colors cursor-pointer"
          >
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Audit Governance &amp; QA</span>
          </button>
          <div className="text-[10px] text-slate-500 text-center">
            Anggota 2 · Data Analyst &amp; Frontend
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-950/60"
            onClick={() => setMobileNavOpen(false)}
          />
          <div className="relative w-68 bg-slate-900 text-slate-100 flex flex-col h-full z-10">
            <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
              <span className="font-bold text-sm">IHMI Platform</span>
              <button
                onClick={() => setMobileNavOpen(false)}
                className="p-1.5 rounded-lg hover:bg-slate-800"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <nav className="flex-1 p-3 space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon
                const active = activeTab === item.id
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      setActiveTab(item.id)
                      setMobileNavOpen(false)
                    }}
                    className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-left ${
                      active ? 'bg-indigo-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    <span className="text-xs font-semibold">{item.label}</span>
                  </button>
                )
              })}
            </nav>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Topbar */}
        <header className="sticky top-0 z-20 bg-white/90 backdrop-blur-md border-b border-slate-200 px-4 md:px-8 py-3.5 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileNavOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100"
              aria-label="Buka menu navigasi"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div>
              <h1 className="text-base md:text-lg font-bold text-slate-900 leading-tight">
                {currentNav.label}
              </h1>
              <p className="text-[11px] text-slate-500 hidden sm:block">{currentNav.subtitle}</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                goldOnline
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-slate-100 text-slate-600 border-slate-200'
              }`}
              title={`Data API Base: ${apiInfo.dataApiBase}`}
            >
              {goldOnline ? (
                <Radio className="w-3 h-3 text-emerald-600 animate-pulse" />
              ) : (
                <Database className="w-3 h-3 text-slate-500" />
              )}
              <span>{goldOnline ? 'Gold API: Live' : 'Gold Snapshot'}</span>
            </span>

            <span
              className={`hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                predictOnline
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                  : 'bg-amber-50 text-amber-700 border-amber-200'
              }`}
              title={`Predict API Base: ${apiInfo.predictApiBase}`}
            >
              {predictOnline ? (
                <Radio className="w-3 h-3 text-emerald-600 animate-pulse" />
              ) : (
                <Sparkles className="w-3 h-3" />
              )}
              <span>{predictOnline ? 'ML API: Live' : 'ML: Contract Preview'}</span>
            </span>

            <button
              onClick={() => setGovernanceOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100"
              aria-label="Audit Governance"
            >
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
            </button>
          </div>
        </header>

        {/* Page Container */}
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 md:px-8 py-6">
          {activeTab === 'overview' && (
            <OverviewPage bundle={bundle} goldOnline={goldOnline} onNavigate={setActiveTab} />
          )}
          {activeTab === 'market' && <MarketPage bundle={bundle} goldOnline={goldOnline} />}
          {activeTab === 'policy' && <PolicyPage bundle={bundle} />}
          {activeTab === 'supply' && <SupplyPage bundle={bundle} goldOnline={goldOnline} />}
          {activeTab === 'predict' && (
            <PredictPage
              bundle={bundle}
              goldOnline={goldOnline}
              predictOnline={predictOnline}
            />
          )}

          <ProvenanceFooter />
        </main>
      </div>

      <GovernanceModal
        open={governanceOpen}
        onClose={() => setGovernanceOpen(false)}
        bundle={bundle}
      />
    </div>
  )
}

export default App
