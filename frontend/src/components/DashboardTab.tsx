import React from 'react'
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import { RefreshCw, RotateCcw, Search, Sparkles, Sliders } from 'lucide-react'
import type {
  AnomaliesBreakdown,
  FilterState,
  InspectionItem,
  KpiSummary,
  PaginatedInspections,
  TrendPoint,
} from '../types'

interface DashboardTabProps {
  kpis: KpiSummary | null
  trends: TrendPoint[]
  anomalies: AnomaliesBreakdown | null
  products: PaginatedInspections | null
  filterOptions: { categories: string[]; lines: { line_code: string; line_name: string }[] }
  filters: FilterState
  page: number
  loading: boolean
  onChangeFilters: (next: FilterState) => void
  onResetFilters: () => void
  onPageChange: (page: number) => void
  onRefresh: () => void
  onInspectShap: (item: InspectionItem) => void
  onOpenWhatIf: (item: InspectionItem) => void
}

export const DashboardTab: React.FC<DashboardTabProps> = ({
  kpis,
  trends,
  anomalies,
  products,
  filterOptions,
  filters,
  page,
  loading,
  onChangeFilters,
  onResetFilters,
  onPageChange,
  onRefresh,
  onInspectShap,
  onOpenWhatIf,
}) => {
  const totalPages = products ? Math.max(1, Math.ceil(products.total / products.page_size)) : 1

  return (
    <div className="space-y-6">
      {/* Barre de filtres dynamiques */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={filters.search}
              onChange={(e) => onChangeFilters({ ...filters, search: e.target.value })}
              placeholder="Rechercher SKU ou produit..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 pl-9 pr-3 py-1.5 text-sm text-white focus:border-blue-500 focus:outline-none"
            />
          </div>

          <select
            value={filters.category}
            onChange={(e) => onChangeFilters({ ...filters, category: e.target.value })}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200"
          >
            <option value="">Toutes catégories</option>
            {filterOptions.categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            value={filters.line_code}
            onChange={(e) => onChangeFilters({ ...filters, line_code: e.target.value })}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200"
          >
            <option value="">Toutes lignes</option>
            {filterOptions.lines.map((l) => (
              <option key={l.line_code} value={l.line_code}>
                {l.line_code}
              </option>
            ))}
          </select>

          <select
            value={filters.status}
            onChange={(e) => onChangeFilters({ ...filters, status: e.target.value })}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200"
          >
            <option value="">Tous statuts</option>
            <option value="CONFORME">CONFORME</option>
            <option value="DEFAILLANT">DEFAILLANT</option>
          </select>

          <select
            value={filters.min_risk ?? ''}
            onChange={(e) =>
              onChangeFilters({
                ...filters,
                min_risk: e.target.value === '' ? null : Number(e.target.value),
              })
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200"
          >
            <option value="">Risque ML : Tous</option>
            <option value="0.5">Risque ≥ 50 %</option>
            <option value="0.7">Risque ≥ 70 %</option>
            <option value="0.8">Risque ≥ 80 %</option>
          </select>

          <select
            value={filters.days ?? ''}
            onChange={(e) =>
              onChangeFilters({
                ...filters,
                days: e.target.value === '' ? null : Number(e.target.value),
              })
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-slate-200"
          >
            <option value="">Toute la période (90j)</option>
            <option value="30">30 derniers jours</option>
            <option value="14">14 derniers jours</option>
            <option value="7">7 derniers jours</option>
          </select>

          <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={filters.predicted_only}
              onChange={(e) => onChangeFilters({ ...filters, predicted_only: e.target.checked })}
              className="rounded border-slate-600 bg-slate-950"
            />
            Prédits à risque uniquement
          </label>

          <button
            onClick={onResetFilters}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Réinitialiser
          </button>

          <button
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Actualiser
          </button>
        </div>
      </div>

      {/* Cartes KPI */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <KpiCard label="Inspections analysées" value={kpis?.total_inspections ?? '—'} sub={`${kpis?.distinct_products ?? 0} produits`} />
        <KpiCard label="Produits conformes" value={kpis?.conforming_count ?? '—'} tone="emerald" />
        <KpiCard label="Produits défaillants" value={kpis?.defective_count ?? '—'} tone="rose" />
        <KpiCard label="Taux de défaillance" value={kpis ? `${kpis.failure_rate_pct}%` : '—'} tone="amber" />
        <KpiCard
          label="Prédits à risque (ML)"
          value={kpis ? `${kpis.ml_predicted_defective_count}` : '—'}
          sub={kpis ? `${kpis.ml_positive_rate_pct}% positifs` : ''}
          tone="blue"
        />
        <KpiCard label="Alertes actives" value={kpis?.active_alerts_count ?? '—'} tone="violet" />
      </div>

      {/* Graphiques */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Évolution temporelle — Taux de défaillance & Risque ML (%)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Legend />
                <Area type="monotone" dataKey="failure_rate_pct" name="Défaillance réelle (%)" stroke="#f43f5e" fill="#f43f5e33" />
                <Area type="monotone" dataKey="avg_risk_pct" name="Risque ML moyen (%)" stroke="#3b82f6" fill="#3b82f633" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Répartition des anomalies & Catégories à risque</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={anomalies?.by_anomaly_type ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="anomaly_type" tick={{ fill: '#94a3b8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Bar dataKey="count" name="Occurrences" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Tableau détaillé */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800">
          <h3 className="text-sm font-semibold text-white">
            Inspections & Prédictions ML ({products?.total ?? 0} résultats)
          </h3>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <button
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="px-2.5 py-1 rounded border border-slate-700 disabled:opacity-40 hover:bg-slate-800"
            >
              Précédent
            </button>
            <span>
              Page {page} / {totalPages}
            </span>
            <button
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="px-2.5 py-1 rounded border border-slate-700 disabled:opacity-40 hover:bg-slate-800"
            >
              Suivant
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/70 text-slate-400 uppercase">
              <tr>
                <th className="px-3 py-2.5">ID / SKU</th>
                <th className="px-3 py-2.5">Produit</th>
                <th className="px-3 py-2.5">Catégorie / Ligne</th>
                <th className="px-3 py-2.5">Capteurs clés</th>
                <th className="px-3 py-2.5">Statut</th>
                <th className="px-3 py-2.5">Risque ML</th>
                <th className="px-3 py-2.5 text-right">Actions IA</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {products?.items.map((item) => (
                <tr key={item.inspection_id} className="hover:bg-slate-800/40">
                  <td className="px-3 py-2.5">
                    <div className="font-mono text-slate-200">#{item.inspection_id}</div>
                    <div className="text-[11px] text-slate-400">{item.sku}</div>
                  </td>
                  <td className="px-3 py-2.5">
                    <div className="font-medium text-white">{item.product_name}</div>
                    <div className="text-[11px] text-slate-400">{item.inspected_at.slice(0, 10)}</div>
                  </td>
                  <td className="px-3 py-2.5">
                    <div className="text-slate-200">{item.category}</div>
                    <div className="text-[11px] text-slate-400">{item.line_code}</div>
                  </td>
                  <td className="px-3 py-2.5 text-slate-300 font-mono text-[11px]">
                    {item.temperature_c}°C | {item.vibration_mms}mm/s | Soudure {item.solder_quality_score}
                  </td>
                  <td className="px-3 py-2.5">
                    <span
                      className={`inline-flex px-2 py-0.5 rounded-full text-[11px] font-medium ${
                        item.is_defective
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-emerald-500/20 text-emerald-300'
                      }`}
                    >
                      {item.status}
                    </span>
                    {item.anomaly_type !== 'NONE' && (
                      <div className="text-[10px] text-amber-300 mt-0.5">{item.anomaly_type}</div>
                    )}
                  </td>
                  <td className="px-3 py-2.5">
                    {item.failure_probability !== null ? (
                      <div>
                        <span className="font-semibold text-white">
                          {(item.failure_probability * 100).toFixed(1)}%
                        </span>
                        <span
                          className={`ml-1.5 text-[10px] px-1.5 py-0.5 rounded ${
                            item.risk_level === 'CRITICAL'
                              ? 'bg-rose-600/30 text-rose-200'
                              : item.risk_level === 'HIGH'
                              ? 'bg-amber-600/30 text-amber-200'
                              : 'bg-slate-700 text-slate-300'
                          }`}
                        >
                          {item.risk_level}
                        </span>
                      </div>
                    ) : (
                      '—'
                    )}
                  </td>
                  <td className="px-3 py-2.5 text-right space-x-1.5">
                    <button
                      onClick={() => onInspectShap(item)}
                      className="inline-flex items-center gap-1 rounded bg-teal-600/20 hover:bg-teal-600/40 text-teal-300 px-2 py-1 text-[11px]"
                    >
                      <Sparkles className="w-3 h-3" />
                      SHAP
                    </button>
                    <button
                      onClick={() => onOpenWhatIf(item)}
                      className="inline-flex items-center gap-1 rounded bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 px-2 py-1 text-[11px]"
                    >
                      <Sliders className="w-3 h-3" />
                      What-if
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

const KpiCard: React.FC<{
  label: string
  value: string | number
  sub?: string
  tone?: 'slate' | 'emerald' | 'rose' | 'amber' | 'blue' | 'violet'
}> = ({ label, value, sub, tone = 'slate' }) => {
  const toneClasses: Record<string, string> = {
    slate: 'border-slate-800 text-white',
    emerald: 'border-emerald-500/30 text-emerald-300',
    rose: 'border-rose-500/30 text-rose-300',
    amber: 'border-amber-500/30 text-amber-300',
    blue: 'border-blue-500/30 text-blue-300',
    violet: 'border-violet-500/30 text-violet-300',
  }
  return (
    <div className={`rounded-xl border bg-slate-900/70 p-4 ${toneClasses[tone]}`}>
      <div className="text-xs text-slate-400">{label}</div>
      <div className="text-2xl font-bold mt-1">{value}</div>
      {sub && <div className="text-[11px] text-slate-400 mt-0.5">{sub}</div>}
    </div>
  )
}
