import React, { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { Brain, Sparkles, Info } from 'lucide-react'
import { api } from '../api/client'
import type { InspectionItem, LocalXaiResult } from '../types'

interface MlXaiTabProps {
  mlMetrics: Record<string, unknown> | null
  globalShap: { feature: string; mean_abs_shap: number }[]
  selectedInspection: InspectionItem | null
  localXai: LocalXaiResult | null
  onLocalXaiLoaded: (res: LocalXaiResult) => void
}

export const MlXaiTab: React.FC<MlXaiTabProps> = ({
  mlMetrics,
  globalShap,
  selectedInspection,
  localXai,
  onLocalXaiLoaded,
}) => {
  const [form, setForm] = useState({
    temperature_c: selectedInspection?.temperature_c ?? 76.5,
    vibration_mms: selectedInspection?.vibration_mms ?? 4.2,
    voltage_v: selectedInspection?.voltage_v ?? 231.0,
    current_a: selectedInspection?.current_a ?? 9.5,
    humidity_pct: selectedInspection?.humidity_pct ?? 48.0,
    cycle_time_sec: selectedInspection?.cycle_time_sec ?? 49.0,
    solder_quality_score: selectedInspection?.solder_quality_score ?? 68.0,
    ambient_noise_db: selectedInspection?.ambient_noise_db ?? 74.0,
    operating_hours: selectedInspection?.operating_hours ?? 1100.0,
    maintenance_age_days: selectedInspection?.maintenance_age_days ?? 46,
    category: selectedInspection?.category ?? 'Power Modules',
    line_code: selectedInspection?.line_code ?? 'LINE-B',
  })

  useEffect(() => {
    if (selectedInspection) {
      setForm({
        temperature_c: selectedInspection.temperature_c,
        vibration_mms: selectedInspection.vibration_mms,
        voltage_v: selectedInspection.voltage_v,
        current_a: selectedInspection.current_a,
        humidity_pct: selectedInspection.humidity_pct,
        cycle_time_sec: selectedInspection.cycle_time_sec,
        solder_quality_score: selectedInspection.solder_quality_score,
        ambient_noise_db: selectedInspection.ambient_noise_db,
        operating_hours: selectedInspection.operating_hours,
        maintenance_age_days: selectedInspection.maintenance_age_days,
        category: selectedInspection.category,
        line_code: selectedInspection.line_code,
      })
    }
  }, [selectedInspection])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handlePredictAndExplain = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const res = (await api.xaiLocal({ features: form })) as LocalXaiResult
      onLocalXaiLoaded(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur ML/XAI')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Métriques ML Demo */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
          <div className="flex items-center gap-2">
            <Brain className="w-5 h-5 text-blue-400" />
            <h3 className="text-base font-semibold text-white">
              Modèle ML Demo ({String(mlMetrics?.model_version ?? 'xgb-demo')})
            </h3>
          </div>
          <span className="text-xs px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
            Entraîné exclusivement sur données synthétiques Demo
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          <MetricBox label="ROC-AUC Test" val={mlMetrics?.roc_auc} />
          <MetricBox label="F1-Score" val={mlMetrics?.f1_score} />
          <MetricBox label="Accuracy" val={mlMetrics?.accuracy} />
          <MetricBox label="Precision" val={mlMetrics?.precision} />
          <MetricBox label="Recall" val={mlMetrics?.recall} />
        </div>
      </div>

      {/* SHAP Global + Prédiction/SHAP Local */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <h3 className="text-sm font-semibold text-white mb-1">Importance Globale des Variables (SHAP)</h3>
          <p className="text-xs text-slate-400 mb-3">Moyenne des contributions |SHAP| sur échantillon Demo</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={globalShap} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={130} tick={{ fill: '#cbd5e1', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Bar dataKey="mean_abs_shap" name="|SHAP| moyen" fill="#14b8a6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Formulaire de prédiction manuelle + XAI */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-teal-400" />
            Tester une Prédiction ML & Explication SHAP Locale
          </h3>
          <form onSubmit={handlePredictAndExplain} className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            {(
              [
                ['temperature_c', 'Température (°C)'],
                ['vibration_mms', 'Vibration (mm/s)'],
                ['solder_quality_score', 'Qualité soudure'],
                ['voltage_v', 'Tension (V)'],
                ['current_a', 'Courant (A)'],
                ['maintenance_age_days', 'Âge maint. (j)'],
                ['cycle_time_sec', 'Temps cycle (s)'],
                ['humidity_pct', 'Humidité (%)'],
                ['operating_hours', 'Heures fonct.'],
              ] as const
            ).map(([field, label]) => (
              <div key={field}>
                <label className="block text-slate-400 mb-1">{label}</label>
                <input
                  type="number"
                  step="0.1"
                  value={form[field]}
                  onChange={(e) => setForm({ ...form, [field]: Number(e.target.value) })}
                  className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
                />
              </div>
            ))}
            <div>
              <label className="block text-slate-400 mb-1">Catégorie</label>
              <select
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
              >
                <option>Power Modules</option>
                <option>Smart Sensors</option>
                <option>Motor Controllers</option>
                <option>IoT Gateways</option>
                <option>Safety Relays</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Ligne</label>
              <select
                value={form.line_code}
                onChange={(e) => setForm({ ...form, line_code: e.target.value })}
                className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
              >
                <option>LINE-A</option>
                <option>LINE-B</option>
                <option>LINE-C</option>
                <option>LINE-D</option>
              </select>
            </div>
            <div className="col-span-2 sm:col-span-3 pt-1">
              {error && <div className="text-rose-400 mb-2">{error}</div>}
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-teal-600 hover:bg-teal-500 py-2 font-semibold text-white disabled:opacity-50"
              >
                {loading ? 'Calcul ML + SHAP...' : 'Prédire & Expliquer avec SHAP'}
              </button>
            </div>
          </form>
        </div>
      </div>

      {/* Résultat SHAP local */}
      {localXai && (
        <div className="rounded-xl border border-teal-500/30 bg-slate-900/80 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-white">
                Explication SHAP Locale {localXai.context?.sku ? `— ${localXai.context.sku} (#${localXai.context.inspection_id})` : ''}
              </h3>
              <p className="text-xs text-slate-300 mt-1">{localXai.natural_language_explanation}</p>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold text-white">
                {(localXai.prediction.failure_probability * 100).toFixed(1)}%
              </div>
              <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-amber-300">
                {localXai.prediction.risk_level} ({localXai.prediction.predicted_defective ? 'DÉFAILLANT' : 'CONFORME'})
              </span>
            </div>
          </div>

          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={localXai.contributions.slice(0, 8)} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={130} tick={{ fill: '#cbd5e1', fontSize: 11 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Bar dataKey="shap_value" name="Contribution SHAP (+ risque / - protège)">
                  {localXai.contributions.slice(0, 8).map((entry) => (
                    <Cell
                      key={entry.feature}
                      fill={entry.shap_value >= 0 ? '#f43f5e' : '#10b981'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="flex items-start gap-2 rounded-lg bg-slate-950/70 p-3 text-[11px] text-slate-400">
            <Info className="w-4 h-4 shrink-0 text-blue-400 mt-0.5" />
            <span>{localXai.causality_disclaimer}</span>
          </div>
        </div>
      )}
    </div>
  )
}

const MetricBox: React.FC<{ label: string; val: unknown }> = ({ label, val }) => (
  <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
    <div className="text-[11px] text-slate-400">{label}</div>
    <div className="text-lg font-bold text-white mt-0.5">
      {typeof val === 'number' ? val.toFixed(3) : '—'}
    </div>
  </div>
)
