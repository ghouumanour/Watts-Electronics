import React from 'react'
import { AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react'
import type { SmartAlertItem } from '../types'

interface AlertsTabProps {
  alerts: SmartAlertItem[]
  userRole: string
  onRefresh: () => void
  onAck: (id: number) => void
  ackError: string | null
}

export const AlertsTab: React.FC<AlertsTabProps> = ({
  alerts,
  userRole,
  onRefresh,
  onAck,
  ackError,
}) => {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white">Smart Alerts & Détection d'Anomalies</h3>
          <p className="text-xs text-slate-400">
            Distinction claire entre dérives statistiques (capteurs/ML) et pics de défaillances confirmées.
          </p>
        </div>
        <button
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 px-3 py-1.5 text-xs font-medium text-white"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Recalculer les alertes
        </button>
      </div>

      {ackError && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
          {ackError}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {alerts.map((a) => (
          <div
            key={a.id}
            className={`rounded-xl border p-4 ${
              a.is_acknowledged
                ? 'border-slate-800 bg-slate-900/40 opacity-70'
                : a.severity === 'CRITICAL'
                ? 'border-rose-500/50 bg-rose-950/20'
                : 'border-amber-500/40 bg-slate-900/80'
            }`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <AlertTriangle
                  className={`w-4 h-4 ${
                    a.severity === 'CRITICAL' ? 'text-rose-400' : 'text-amber-400'
                  }`}
                />
                <span className="text-xs font-mono text-slate-400">{a.alert_code}</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                  {a.alert_type}
                </span>
                <span
                  className={`text-[10px] px-2 py-0.5 rounded font-semibold ${
                    a.severity === 'CRITICAL'
                      ? 'bg-rose-500/30 text-rose-200'
                      : 'bg-amber-500/30 text-amber-200'
                  }`}
                >
                  {a.severity}
                </span>
              </div>
            </div>

            <h4 className="text-sm font-semibold text-white mt-2">{a.title}</h4>
            <p className="text-xs text-slate-300 mt-1">{a.description}</p>
            <p className="text-[11px] text-slate-400 mt-2 italic">{a.justification}</p>

            <div className="mt-3 pt-2 border-t border-slate-800 flex items-center justify-between text-[11px] text-slate-400">
              <span>
                Mesuré : <strong className="text-white">{a.metric_value}</strong> / Seuil : {a.threshold_value}
              </span>
              {a.is_acknowledged ? (
                <span className="inline-flex items-center gap-1 text-emerald-400">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Acquittée
                </span>
              ) : (
                <button
                  onClick={() => onAck(a.id)}
                  title={
                    userRole === 'demo_viewer'
                      ? 'Rôle analyst ou admin requis pour acquitter'
                      : 'Acquitter cette alerte'
                  }
                  className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
                >
                  Acquitter
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
