import React, { useCallback, useEffect, useState } from 'react'
import {
  LayoutDashboard,
  Brain,
  Bell,
  Sliders,
  FileBarChart2,
  LogOut,
  ShieldCheck,
} from 'lucide-react'
import { api, getAuthToken, setAuthToken } from './api/client'
import { LoginView } from './components/LoginView'
import { DashboardTab } from './components/DashboardTab'
import { MlXaiTab } from './components/MlXaiTab'
import { AlertsTab } from './components/AlertsTab'
import { WhatIfTab } from './components/WhatIfTab'
import { ReportsEvalTab } from './components/ReportsEvalTab'
import { ChatbotPanel } from './components/ChatbotPanel'
import type {
  AIEvaluationResult,
  AnomaliesBreakdown,
  CopilotAction,
  FilterState,
  HealthResponse,
  InspectionItem,
  KpiSummary,
  LocalXaiResult,
  PaginatedInspections,
  SmartAlertItem,
  TrendPoint,
  UserProfile,
} from './types'

type TabId = 'dashboard' | 'ml' | 'alerts' | 'whatif' | 'reports'

const DEFAULT_FILTERS: FilterState = {
  category: '',
  line_code: '',
  status: '',
  min_risk: null,
  days: null,
  predicted_only: false,
  search: '',
}

export const App: React.FC = () => {
  const [user, setUser] = useState<UserProfile | null>(null)
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [activeTab, setActiveTab] = useState<TabId>('dashboard')
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS)
  const [page, setPage] = useState(1)
  const [loadingDash, setLoadingDash] = useState(false)

  const [filterOptions, setFilterOptions] = useState<{
    categories: string[]
    lines: { line_code: string; line_name: string }[]
    products: { sku: string; product_name: string; category: string }[]
  }>({ categories: [], lines: [], products: [] })

  const [kpis, setKpis] = useState<KpiSummary | null>(null)
  const [trends, setTrends] = useState<TrendPoint[]>([])
  const [anomalies, setAnomalies] = useState<AnomaliesBreakdown | null>(null)
  const [products, setProducts] = useState<PaginatedInspections | null>(null)
  const [mlMetrics, setMlMetrics] = useState<Record<string, unknown> | null>(null)
  const [globalShap, setGlobalShap] = useState<{ feature: string; mean_abs_shap: number }[]>([])
  const [selectedInspection, setSelectedInspection] = useState<InspectionItem | null>(null)
  const [localXai, setLocalXai] = useState<LocalXaiResult | null>(null)
  const [alerts, setAlerts] = useState<SmartAlertItem[]>([])
  const [ackError, setAckError] = useState<string | null>(null)
  const [reports, setReports] = useState<{ filename: string; size_bytes: number; download_url: string }[]>([])
  const [evaluation, setEvaluation] = useState<AIEvaluationResult | null>(null)

  useEffect(() => {
    api.health().then((h) => setHealth(h as HealthResponse)).catch(() => null)
    if (getAuthToken()) {
      api.me().then(setUser).catch(() => setAuthToken(null))
    }
  }, [])

  const buildParams = useCallback((f: FilterState, p = 1): URLSearchParams => {
    const params = new URLSearchParams()
    if (f.category) params.set('category', f.category)
    if (f.line_code) params.set('line_code', f.line_code)
    if (f.status) params.set('status', f.status)
    if (f.min_risk !== null) params.set('min_risk', String(f.min_risk))
    if (f.days !== null) {
      const end = new Date('2026-12-05T23:59:59')
      const start = new Date(end.getTime() - f.days * 86400 * 1000)
      params.set('start_date', start.toISOString())
    }
    if (f.predicted_only) params.set('predicted_only', 'true')
    if (f.search.trim()) params.set('search', f.search.trim())
    params.set('page', String(p))
    params.set('page_size', '12')
    return params
  }, [])

  const refreshDashboard = useCallback(async () => {
    if (!user) return
    setLoadingDash(true)
    try {
      const params = buildParams(filters, page)
      const [k, t, a, pr] = await Promise.all([
        api.kpis(params),
        api.trends(params),
        api.anomalies(params),
        api.products(params),
      ])
      setKpis(k as KpiSummary)
      setTrends(t as TrendPoint[])
      setAnomalies(a as AnomaliesBreakdown)
      setProducts(pr as PaginatedInspections)
    } finally {
      setLoadingDash(false)
    }
  }, [user, filters, page, buildParams])

  const loadInitialData = useCallback(async () => {
    if (!user) return
    const [opts, metrics, gShap, al, reps, ev] = await Promise.all([
      api.filters(),
      api.mlMetrics().catch(() => null),
      api.xaiGlobal().catch(() => ({ features: [] })),
      api.alerts().catch(() => []),
      api.listReports().catch(() => []),
      api.evalLatest().catch(() => null),
    ])
    setFilterOptions(opts)
    setMlMetrics(metrics as Record<string, unknown> | null)
    setGlobalShap(((gShap as { features?: { feature: string; mean_abs_shap: number }[] })?.features) || [])
    setAlerts(al as SmartAlertItem[])
    setReports(reps)
    setEvaluation(ev as AIEvaluationResult | null)
  }, [user])

  useEffect(() => {
    if (user) {
      loadInitialData()
    }
  }, [user, loadInitialData])

  useEffect(() => {
    refreshDashboard()
  }, [refreshDashboard])

  const handleApplyCopilotActions = (actions: CopilotAction[]) => {
    let nextFilters = { ...filters }
    for (const act of actions) {
      if (act.action === 'RESET_FILTERS') {
        nextFilters = { ...DEFAULT_FILTERS }
        setActiveTab('dashboard')
      } else if (act.action === 'FILTER_STATUS') {
        nextFilters.status = String(act.params.status || '')
        setActiveTab('dashboard')
      } else if (act.action === 'FILTER_CATEGORY') {
        nextFilters.category = String(act.params.category || '')
        setActiveTab('dashboard')
      } else if (act.action === 'FILTER_LINE') {
        nextFilters.line_code = String(act.params.line_code || '')
        setActiveTab('dashboard')
      } else if (act.action === 'FILTER_MIN_RISK') {
        nextFilters.min_risk = Number(act.params.min_risk ?? 0.7)
        setActiveTab('dashboard')
      } else if (act.action === 'FILTER_DATE_RANGE') {
        nextFilters.days = Number(act.params.days ?? 30)
        setActiveTab('dashboard')
      } else if (act.action === 'SHOW_PREDICTED_ONLY') {
        nextFilters.predicted_only = Boolean(act.params.predicted_only)
        setActiveTab('dashboard')
      } else if (act.action === 'SHOW_ANOMALIES') {
        setActiveTab('dashboard')
      } else if (act.action === 'OPEN_TAB') {
        const t = String(act.params.tab || 'dashboard')
        if (t === 'alerts' || t === 'ml' || t === 'whatif' || t === 'reports' || t === 'dashboard') {
          setActiveTab(t)
          if (t === 'reports') {
            api.listReports().then(setReports).catch(() => null)
          } else if (t === 'alerts') {
            api.alerts().then((a) => setAlerts(a as SmartAlertItem[])).catch(() => null)
          }
        } else if (t === 'evaluation') {
          setActiveTab('reports')
        }
      }
    }
    setPage(1)
    setFilters(nextFilters)
  }

  const handleInspectShap = async (item: InspectionItem) => {
    setSelectedInspection(item)
    setActiveTab('ml')
    try {
      const res = (await api.xaiLocal({ inspection_id: item.inspection_id })) as LocalXaiResult
      setLocalXai(res)
    } catch {
      // handled in tab
    }
  }

  const handleOpenWhatIf = (item: InspectionItem) => {
    setSelectedInspection(item)
    setActiveTab('whatif')
  }

  const handleAckAlert = async (id: number) => {
    setAckError(null)
    try {
      await api.ackAlert(id)
      const next = (await api.alerts()) as SmartAlertItem[]
      setAlerts(next)
    } catch (err) {
      setAckError(err instanceof Error ? err.message : 'Permission insuffisante')
    }
  }

  if (!user) {
    return <LoginView onSuccess={setUser} />
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-slate-800 bg-slate-950/95 backdrop-blur px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="text-lg font-bold tracking-tight text-white">Watts AI Copilot</span>
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 text-[11px] font-medium text-amber-300">
            <ShieldCheck className="w-3.5 h-3.5" />
            DEMO SYNTHÉTIQUE ({health?.llm_mode ?? 'local_demo'})
          </span>
        </div>

        <nav className="flex flex-wrap gap-1.5 text-xs">
          {(
            [
              ['dashboard', 'Dashboard KPI', LayoutDashboard],
              ['ml', 'ML & SHAP', Brain],
              ['alerts', `Alertes (${alerts.filter((a) => !a.is_acknowledged).length})`, Bell],
              ['whatif', 'What-if', Sliders],
              ['reports', 'Rapports & Éval IA', FileBarChart2],
            ] as const
          ).map(([id, label, Icon]) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-medium transition ${
                activeTab === id
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-300 hover:bg-slate-800'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {label}
            </button>
          ))}
        </nav>

        <div className="flex items-center gap-3 text-xs">
          <div className="text-right">
            <div className="font-medium text-white">{user.full_name}</div>
            <div className="text-[11px] text-slate-400">Rôle : {user.role}</div>
          </div>
          <button
            onClick={() => {
              setAuthToken(null)
              setUser(null)
            }}
            className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800"
            title="Déconnexion"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </header>

      {/* Main layout: Content + Persistent Chatbot Copilot */}
      <main className="max-w-[1680px] mx-auto p-5 grid grid-cols-1 xl:grid-cols-12 gap-5">
        <section className="xl:col-span-8">
          {activeTab === 'dashboard' && (
            <DashboardTab
              kpis={kpis}
              trends={trends}
              anomalies={anomalies}
              products={products}
              filterOptions={filterOptions}
              filters={filters}
              page={page}
              loading={loadingDash}
              onChangeFilters={(f) => {
                setPage(1)
                setFilters(f)
              }}
              onResetFilters={() => {
                setPage(1)
                setFilters(DEFAULT_FILTERS)
              }}
              onPageChange={setPage}
              onRefresh={refreshDashboard}
              onInspectShap={handleInspectShap}
              onOpenWhatIf={handleOpenWhatIf}
            />
          )}

          {activeTab === 'ml' && (
            <MlXaiTab
              mlMetrics={mlMetrics}
              globalShap={globalShap}
              selectedInspection={selectedInspection}
              localXai={localXai}
              onLocalXaiLoaded={setLocalXai}
            />
          )}

          {activeTab === 'alerts' && (
            <AlertsTab
              alerts={alerts}
              userRole={user.role}
              ackError={ackError}
              onRefresh={async () => {
                const next = (await api.refreshAlerts()) as SmartAlertItem[]
                setAlerts(next)
              }}
              onAck={handleAckAlert}
            />
          )}

          {activeTab === 'whatif' && (
            <WhatIfTab selectedInspection={selectedInspection} products={filterOptions.products} />
          )}

          {activeTab === 'reports' && (
            <ReportsEvalTab
              reports={reports}
              evaluation={evaluation}
              onReportsUpdated={async () => setReports(await api.listReports())}
              onEvaluationUpdated={setEvaluation}
            />
          )}
        </section>

        <section className="xl:col-span-4">
          <ChatbotPanel onApplyCopilotActions={handleApplyCopilotActions} />
        </section>
      </main>
    </div>
  )
}

export default App
