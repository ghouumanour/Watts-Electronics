import React, { useEffect, useState } from 'react'
import { Bot, Send, Plus, Database, BookOpen, Wand2 } from 'lucide-react'
import { api } from '../api/client'
import type { ChatResponse, CopilotAction } from '../types'

interface MessageEntry {
  sender: 'user' | 'assistant'
  text: string
  intent?: string
  confidence?: number
  llm_mode?: string
  generated_sql?: string | null
  sources?: { title: string; source_path: string; score?: number }[]
  copilot_actions?: CopilotAction[]
}

interface ChatbotPanelProps {
  onApplyCopilotActions: (actions: CopilotAction[]) => void
}

const QUICK_PROMPTS = [
  'Combien de produits ont été analysés ?',
  'Quel est le taux de défaillance ?',
  'Quels produits présentent le plus grand risque ?',
  'Pourquoi ce produit WE-DEMO-001 est-il considéré comme risqué ?',
  'Affiche uniquement les produits défaillants',
  'Que se passe-t-il si la température augmente de 10 % ?',
  'Quelle est la procédure qualité pour la surveillance thermique ?',
  'Génère un rapport qualité PDF',
]

export const ChatbotPanel: React.FC<ChatbotPanelProps> = ({ onApplyCopilotActions }) => {
  const [sessionUuid, setSessionUuid] = useState<string | null>(null)
  const [sessions, setSessions] = useState<{ session_uuid: string; title: string; updated_at: string }[]>([])
  const [messages, setMessages] = useState<MessageEntry[]>([
    {
      sender: 'assistant',
      text: 'Bonjour ! Je suis Watts AI Copilot (mode Demo synthétique). Posez vos questions qualité, SQL, ML/SHAP, RAG, What-if ou pilotez les filtres du dashboard.',
      intent: 'READY',
      llm_mode: 'local_demo',
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)

  const refreshSessions = () => {
    api.chatSessions().then(setSessions).catch(() => null)
  }

  useEffect(() => {
    refreshSessions()
  }, [])

  const handleLoadSession = async (uuid: string) => {
    if (!uuid) {
      handleNewChat()
      return
    }
    try {
      const data = (await api.chatSessionHistory(uuid)) as {
        session_uuid: string
        messages: {
          sender: 'user' | 'assistant'
          message_text: string
          intent?: string
          confidence?: number
          llm_mode?: string
          generated_sql?: string | null
          sources?: { title: string; source_path: string; score?: number }[]
          copilot_actions?: CopilotAction[]
        }[]
      }
      setSessionUuid(data.session_uuid)
      setMessages(
        data.messages.map((m) => ({
          sender: m.sender,
          text: m.message_text,
          intent: m.intent,
          confidence: m.confidence,
          llm_mode: m.llm_mode,
          generated_sql: m.generated_sql,
          sources: m.sources,
          copilot_actions: m.copilot_actions,
        }))
      )
    } catch {
      // keep current session
    }
  }

  const sendQuestion = async (text: string) => {
    const trimmed = text.trim()
    if (!trimmed || loading) return
    setInput('')
    setMessages((prev) => [...prev, { sender: 'user', text: trimmed }])
    setLoading(true)

    try {
      const res = (await api.chatAsk(trimmed, sessionUuid)) as ChatResponse
      setSessionUuid(res.session_uuid)
      refreshSessions()
      setMessages((prev) => [
        ...prev,
        {
          sender: 'assistant',
          text: res.answer,
          intent: res.intent,
          confidence: res.confidence,
          llm_mode: res.llm_mode,
          generated_sql: res.generated_sql,
          sources: res.sources,
          copilot_actions: res.copilot_actions,
        },
      ])
      if (res.copilot_actions && res.copilot_actions.length > 0) {
        onApplyCopilotActions(res.copilot_actions)
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          sender: 'assistant',
          text: `Erreur : ${err instanceof Error ? err.message : 'Service indisponible'}`,
          intent: 'ERROR',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleNewChat = () => {
    setSessionUuid(null)
    setMessages([
      {
        sender: 'assistant',
        text: 'Nouvelle session démarrée. Comment puis-je vous aider sur les données Demo ?',
        intent: 'READY',
      },
    ])
  }

  return (
    <aside className="flex flex-col h-[calc(100vh-5.5rem)] rounded-xl border border-slate-800 bg-slate-900/90 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800 bg-slate-950/60">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-blue-400" />
          <div>
            <h2 className="text-sm font-semibold text-white">Watts AI Copilot</h2>
            <p className="text-[11px] text-slate-400">Orchestrateur • Text-to-SQL • RAG • SHAP</p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          {sessions.length > 0 && (
            <select
              value={sessionUuid ?? ''}
              onChange={(e) => handleLoadSession(e.target.value)}
              aria-label="Historique des sessions"
              className="max-w-[140px] rounded-lg border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-300"
            >
              <option value="">Session actuelle</option>
              {sessions.map((s) => (
                <option key={s.session_uuid} value={s.session_uuid}>
                  {s.title}
                </option>
              ))}
            </select>
          )}
          <button
            onClick={handleNewChat}
            title="Nouvelle conversation"
            className="p-1.5 rounded-lg border border-slate-700 text-slate-300 hover:bg-slate-800"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Suggestions rapides */}
      <div className="px-3 py-2 border-b border-slate-800 flex gap-1.5 overflow-x-auto bg-slate-950/30">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            onClick={() => sendQuestion(q)}
            className="shrink-0 rounded-full border border-slate-700 bg-slate-900 hover:border-blue-500 px-2.5 py-1 text-[11px] text-slate-300"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Historique des messages */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`rounded-xl p-3 text-xs leading-relaxed ${
              m.sender === 'user'
                ? 'ml-6 bg-blue-600/20 border border-blue-500/30 text-white'
                : 'mr-2 bg-slate-950/80 border border-slate-800 text-slate-200'
            }`}
          >
            {m.sender === 'assistant' && m.intent && (
              <div className="flex flex-wrap items-center gap-1.5 mb-1.5 text-[10px]">
                <span className="px-1.5 py-0.5 rounded bg-blue-500/20 text-blue-300 font-mono">
                  {m.intent}
                </span>
                {m.confidence !== undefined && (
                  <span className="text-slate-400">{Math.round(m.confidence * 100)}%</span>
                )}
                {m.llm_mode && (
                  <span className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">{m.llm_mode}</span>
                )}
              </div>
            )}

            <div className="whitespace-pre-wrap">{m.text}</div>

            {m.generated_sql && (
              <details className="mt-2 rounded border border-slate-800 bg-slate-900 p-2">
                <summary className="cursor-pointer flex items-center gap-1 text-[11px] text-amber-300">
                  <Database className="w-3 h-3" /> SQL généré (READ-ONLY vérifié)
                </summary>
                <pre className="mt-1.5 overflow-x-auto text-[10px] text-slate-300 font-mono">
                  {m.generated_sql}
                </pre>
              </details>
            )}

            {m.sources && m.sources.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {m.sources.map((s, sIdx) => (
                  <span
                    key={sIdx}
                    className="inline-flex items-center gap-1 rounded bg-slate-900 border border-slate-800 px-1.5 py-0.5 text-[10px] text-teal-300"
                  >
                    <BookOpen className="w-2.5 h-2.5" />
                    {s.title}
                  </span>
                ))}
              </div>
            )}

            {m.copilot_actions && m.copilot_actions.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {m.copilot_actions.map((a, aIdx) => (
                  <span
                    key={aIdx}
                    className="inline-flex items-center gap-1 rounded bg-violet-500/20 border border-violet-500/30 px-1.5 py-0.5 text-[10px] text-violet-200"
                  >
                    <Wand2 className="w-2.5 h-2.5" />
                    {a.action}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="text-xs text-slate-400 italic px-2">Analyse orchestrée en cours...</div>
        )}
      </div>

      {/* Zone de saisie */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          sendQuestion(input)
        }}
        className="p-3 border-t border-slate-800 bg-slate-950/70 flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Posez une question en français..."
          className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white focus:border-blue-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 px-3 py-2 text-white"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </aside>
  )
}
