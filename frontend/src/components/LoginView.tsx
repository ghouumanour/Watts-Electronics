import React, { useState } from 'react'
import { ShieldCheck, Cpu, Lock } from 'lucide-react'
import { api, setAuthToken } from '../api/client'
import type { UserProfile } from '../types'

interface LoginViewProps {
  onSuccess: (user: UserProfile) => void
}

export const LoginView: React.FC<LoginViewProps> = ({ onSuccess }) => {
  const [email, setEmail] = useState('professeur@watts-demo.local')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const res = await api.login(email, password)
      setAuthToken(res.access_token)
      onSuccess(res.user)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de connexion')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/90 p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2.5 rounded-xl bg-blue-600/20 text-blue-400">
            <Cpu className="w-7 h-7" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">Watts AI Copilot</h1>
            <p className="text-xs text-slate-400">Analytics & Predictive Maintenance</p>
          </div>
        </div>

        <div className="mb-6 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200 flex gap-2">
          <ShieldCheck className="w-4 h-4 shrink-0 mt-0.5 text-amber-400" />
          <span>
            <strong>Environnement Demo isolé</strong> — Données 100 % synthétiques. Aucune donnée ou connexion Watts Electronics réelle.
          </span>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Email Demo</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              placeholder="professeur@watts-demo.local"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Mot de passe</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
              placeholder="Mot de passe configuré dans .env"
            />
          </div>

          {error && (
            <div className="rounded-lg bg-rose-500/10 border border-rose-500/40 px-3 py-2 text-xs text-rose-300">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 py-2.5 text-sm font-semibold text-white transition"
          >
            <Lock className="w-4 h-4" />
            {loading ? 'Connexion en cours...' : 'Se connecter au Demo'}
          </button>
        </form>

        <p className="mt-5 text-[11px] text-slate-400 leading-relaxed">
          Comptes Demo disponibles : <code className="text-slate-300">professeur@watts-demo.local</code> (jury) ou{' '}
          <code className="text-slate-300">analyst@watts-demo.local</code> (acquittement alertes). Voir{' '}
          <code className="text-slate-300">docs/11_DEMO_GUIDE.md</code>.
        </p>
      </div>
    </div>
  )
}
