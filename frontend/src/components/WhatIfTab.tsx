import React, { useEffect, useState } from 'react'
import { Sliders, ShieldAlert, ArrowRight } from 'lucide-react'
import { api } from '../api/client'
import type { InspectionItem, WhatIfResult } from '../types'

interface WhatIfTabProps {
  selectedInspection: InspectionItem | null
  products: { sku: string; product_name: string; category: string }[]
}

export const WhatIfTab: React.FC<WhatIfTabProps> = ({ selectedInspection, products }) => {
  const [sku, setSku] = useState(selectedInspection?.sku ?? products[0]?.sku ?? 'WE-DEMO-001')

  useEffect(() => {
    if (selectedInspection?.sku) {
      setSku(selectedInspection.sku)
    }
  }, [selectedInspection])
  const [tempPct, setTempPct] = useState(10)
  const [vibPct, setVibPct] = useState(0)
  const [solderPct, setSolderPct] = useState(0)
  const [maintPct, setMaintPct] = useState(0)
  const [result, setResult] = useState<WhatIfResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const percent_changes: Record<string, number> = {}
      if (tempPct !== 0) percent_changes.temperature_c = tempPct
      if (vibPct !== 0) percent_changes.vibration_mms = vibPct
      if (solderPct !== 0) percent_changes.solder_quality_score = solderPct
      if (maintPct !== 0) percent_changes.maintenance_age_days = maintPct

      const payload: Record<string, unknown> = { percent_changes }
      if (selectedInspection && selectedInspection.sku === sku) {
        payload.inspection_id = selectedInspection.inspection_id
      } else {
        payload.product_sku = sku
      }
      const res = (await api.whatIfSimulate(payload)) as WhatIfResult
      setResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur simulation What-if')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="flex items-center gap-2 mb-2">
          <Sliders className="w-5 h-5 text-blue-400" />
          <h3 className="text-base font-semibold text-white">Simulateur What-if (En mémoire uniquement)</h3>
        </div>
        <p className="text-xs text-slate-400 mb-4">
          Modifiez virtuellement des variables capteurs pour observer la réaction du modèle ML Demo sans aucune écriture en base.
        </p>

        <form onSubmit={handleSimulate} className="grid grid-cols-1 md:grid-cols-5 gap-4 items-end text-xs">
          <div>
            <label className="block text-slate-300 mb-1">Produit (SKU)</label>
            <select
              value={sku}
              onChange={(e) => setSku(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
            >
              {products.map((p) => (
                <option key={p.sku} value={p.sku}>
                  {p.sku} — {p.product_name}
                </option>
              ))}
            </select>
          </div>

          <SliderInput label="Température (%)" value={tempPct} onChange={setTempPct} min={-40} max={50} />
          <SliderInput label="Vibration (%)" value={vibPct} onChange={setVibPct} min={-50} max={80} />
          <SliderInput label="Qualité soudure (%)" value={solderPct} onChange={setSolderPct} min={-30} max={30} />
          <SliderInput label="Âge maintenance (%)" value={maintPct} onChange={setMaintPct} min={-80} max={80} />

          <div className="md:col-span-5 flex items-center gap-3">
            <button
              type="submit"
              disabled={loading}
              className="rounded-lg bg-blue-600 hover:bg-blue-500 px-5 py-2 font-semibold text-white disabled:opacity-50"
            >
              {loading ? 'Simulation...' : 'Lancer la simulation What-if'}
            </button>
            {error && <span className="text-rose-400">{error}</span>}
          </div>
        </form>
      </div>

      {result && (
        <div className="rounded-xl border border-blue-500/30 bg-slate-900/80 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-6">
              <div className="rounded-lg border border-slate-800 bg-slate-950/80 px-4 py-3">
                <div className="text-xs text-slate-400">Avant simulation</div>
                <div className="text-2xl font-bold text-white">
                  {(result.before.failure_probability * 100).toFixed(1)}%
                </div>
                <div className="text-xs text-slate-300">{result.before.risk_level}</div>
              </div>

              <ArrowRight className="w-6 h-6 text-blue-400" />

              <div className="rounded-lg border border-blue-500/40 bg-slate-950/80 px-4 py-3">
                <div className="text-xs text-slate-400">Après simulation</div>
                <div className="text-2xl font-bold text-white">
                  {(result.after.failure_probability * 100).toFixed(1)}%
                </div>
                <div className="text-xs text-blue-300">{result.after.risk_level}</div>
              </div>

              <div>
                <div className="text-xs text-slate-400">Écart</div>
                <div
                  className={`text-xl font-bold ${
                    result.delta_percentage_points > 0
                      ? 'text-rose-400'
                      : result.delta_percentage_points < 0
                      ? 'text-emerald-400'
                      : 'text-slate-300'
                  }`}
                >
                  {result.delta_percentage_points > 0 ? '+' : ''}
                  {result.delta_percentage_points} pts
                </div>
              </div>
            </div>

            <span className="text-[11px] px-2.5 py-1 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
              Base de données inchangée ({String(result.database_modified)})
            </span>
          </div>

          <p className="text-xs text-slate-200 leading-relaxed">{result.interpretation}</p>

          {result.applied_changes.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
              {result.applied_changes.map((c) => (
                <div key={c.variable} className="rounded bg-slate-950/60 border border-slate-800 px-3 py-2">
                  <span className="text-slate-400">{c.variable} : </span>
                  <span className="text-slate-200">{c.old_value}</span> →{' '}
                  <strong className="text-white">{c.new_value}</strong>
                </div>
              ))}
            </div>
          )}

          <div className="flex items-start gap-2 text-[11px] text-amber-200 bg-amber-500/10 border border-amber-500/30 rounded-lg p-3">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
            <span>
              Cette simulation illustre la sensibilité du modèle prédictif Demo et ne constitue pas une preuve de causalité physique.
            </span>
          </div>
        </div>
      )}
    </div>
  )
}

const SliderInput: React.FC<{
  label: string
  value: number
  onChange: (val: number) => void
  min: number
  max: number
}> = ({ label, value, onChange, min, max }) => (
  <div>
    <div className="flex justify-between text-slate-300 mb-1">
      <span>{label}</span>
      <span className="font-mono text-white">
        {value > 0 ? `+${value}%` : `${value}%`}
      </span>
    </div>
    <input
      type="range"
      min={min}
      max={max}
      step={5}
      value={value}
      onChange={(e) => onChange(Number(e.target.value))}
      className="w-full accent-blue-500"
    />
  </div>
)
