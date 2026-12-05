import React, { useState } from 'react'
import { FileDown, Play, BarChart3, CheckCircle, XCircle } from 'lucide-react'
import { api } from '../api/client'
import type { AIEvaluationResult } from '../types'

interface ReportsEvalTabProps {
  reports: { filename: string; size_bytes: number; download_url: string }[]
  evaluation: AIEvaluationResult | null
  onReportsUpdated: () => void
  onEvaluationUpdated: (ev: AIEvaluationResult) => void
}

export const ReportsEvalTab: React.FC<ReportsEvalTabProps> = ({
  reports,
  evaluation,
  onReportsUpdated,
  onEvaluationUpdated,
}) => {
  const [reportTitle, setReportTitle] = useState(
    'Rapport Qualité & Maintenance Prédictive — Watts AI Copilot (Demo)'
  )
  const [generating, setGenerating] = useState(false)
  const [evaluating, setEvaluating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleGenerate = async () => {
    setGenerating(true)
    setError(null)
    try {
      await api.generateReport(reportTitle)
      onReportsUpdated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur génération PDF')
    } finally {
      setGenerating(false)
    }
  }

  const handleDownload = async (filename: string) => {
    try {
      const blob = await api.downloadReportBlob(filename)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur téléchargement PDF')
    }
  }

  const handleRunEval = async () => {
    setEvaluating(true)
    setError(null)
    try {
      const res = (await api.evalRun('Benchmark Demo Live')) as AIEvaluationResult
      onEvaluationUpdated(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur évaluation IA')
    } finally {
      setEvaluating(false)
    }
  }

  return (
    <div className="space-y-8">
      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-300">
          {error}
        </div>
      )}

      {/* Section Rapports PDF */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-white">Générateur de Rapports PDF (ReportLab)</h3>
            <p className="text-xs text-slate-400">
              Compile automatiquement les KPI calculés, graphiques catégorie & SHAP, alertes et synthèse IA vérifiée.
            </p>
          </div>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
          >
            <FileDown className="w-4 h-4" />
            {generating ? 'Génération PDF...' : 'Générer un nouveau PDF'}
          </button>
        </div>

        <input
          type="text"
          value={reportTitle}
          onChange={(e) => setReportTitle(e.target.value)}
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
        />

        <div className="divide-y divide-slate-800 rounded-lg border border-slate-800 bg-slate-950/60">
          {reports.length === 0 ? (
            <div className="p-3 text-xs text-slate-400">Aucun rapport PDF généré pour le moment.</div>
          ) : (
            reports.map((r) => (
              <div key={r.filename} className="flex items-center justify-between px-3 py-2 text-xs">
                <div>
                  <span className="font-mono text-white">{r.filename}</span>
                  <span className="ml-2 text-slate-400">({Math.round(r.size_bytes / 1024)} Ko)</span>
                </div>
                <button
                  onClick={() => handleDownload(r.filename)}
                  className="rounded bg-slate-800 hover:bg-slate-700 px-2.5 py-1 text-blue-300"
                >
                  Télécharger
                </button>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Section AI Evaluation Dashboard */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-emerald-400" />
            <div>
              <h3 className="text-base font-semibold text-white">AI Evaluation Dashboard (Métriques réelles)</h3>
              <p className="text-xs text-slate-400">
                Benchmark exécuté en direct sur {evaluation?.total_questions ?? 18} questions synthétiques de référence (mode : {evaluation?.llm_mode ?? '—'}).
              </p>
            </div>
          </div>
          <button
            onClick={handleRunEval}
            disabled={evaluating}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            {evaluating ? 'Exécution benchmark...' : 'Lancer une évaluation réelle'}
          </button>
        </div>

        {evaluation && (
          <>
            <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-7 gap-3">
              <EvalCard label="Intent Accuracy" value={`${(evaluation.intent_accuracy * 100).toFixed(1)}%`} />
              <EvalCard label="Answer Accuracy" value={`${(evaluation.answer_accuracy * 100).toFixed(1)}%`} />
              <EvalCard label="SQL Execution" value={`${(evaluation.sql_execution_accuracy * 100).toFixed(1)}%`} />
              <EvalCard label="RAG Retrieval" value={`${(evaluation.rag_retrieval_quality * 100).toFixed(1)}%`} />
              <EvalCard label="Out-of-Scope" value={`${(evaluation.out_of_scope_accuracy * 100).toFixed(1)}%`} />
              <EvalCard label="Non justifiées" value={`${(evaluation.unjustified_response_rate * 100).toFixed(1)}%`} />
              <EvalCard label="Latence moy." value={`${evaluation.avg_response_time_ms.toFixed(1)} ms`} />
            </div>

            <div className="overflow-x-auto rounded-lg border border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase">
                  <tr>
                    <th className="px-3 py-2">Question de référence</th>
                    <th className="px-3 py-2">Intent attendu / obtenu</th>
                    <th className="px-3 py-2">Source attendue / réelle</th>
                    <th className="px-3 py-2">Latence</th>
                    <th className="px-3 py-2">Statut</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {evaluation.details.map((d, idx) => (
                    <tr key={idx} className="hover:bg-slate-800/40">
                      <td className="px-3 py-2 text-slate-200 max-w-xs">{d.question}</td>
                      <td className="px-3 py-2 font-mono text-[11px]">
                        <span className="text-slate-400">{d.expected_intent}</span> →{' '}
                        <span className="text-white">{d.predicted_intent}</span>
                      </td>
                      <td className="px-3 py-2 text-[11px] text-slate-300">
                        {d.expected_source} / <span className="text-blue-300">{d.actual_source}</span>
                      </td>
                      <td className="px-3 py-2 font-mono text-slate-400">{d.response_time_ms} ms</td>
                      <td className="px-3 py-2">
                        {d.correct ? (
                          <span className="inline-flex items-center gap-1 text-emerald-400">
                            <CheckCircle className="w-3.5 h-3.5" /> OK
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-rose-400">
                            <XCircle className="w-3.5 h-3.5" /> Échec
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

const EvalCard: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
    <div className="text-[11px] text-slate-400">{label}</div>
    <div className="text-lg font-bold text-white mt-0.5">{value}</div>
  </div>
)
