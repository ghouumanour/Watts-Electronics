# 11 — Guide de Démonstration Autonome (Scénario Jury en 15 Étapes)

> Toutes les données manipulées dans ce scénario sont **100 % synthétiques** (`DEMO_SEED=42`).

## Préparation locale rapide (Windows CMD)
1. Copier `.env.example` vers `.env` et définir des mots de passe Demo et un `JWT_SECRET_KEY` aléatoire (>= 32 caractères).
2. Avec Docker Compose : `docker-compose up --build`, puis ouvrir `http://localhost:3000`.
3. Ou en local natif :
   - Backend : `cd backend && .venv\Scripts\activate && python ..\demo\bootstrap.py && uvicorn app.main:app --port 8000`
   - Frontend : `cd frontend && npm run dev` -> ouvrir `http://localhost:5173`.

## Déroulé exact du scénario devant le professeur
1. **Ouvrir la plateforme** : vérifier le badge `DEMO SYNTHÉTIQUE` dans l'en-tête.
2. **Se connecter** avec le compte Demo (`professeur@watts-demo.local`).
3. **Consulter les KPI** sur l'onglet *Dashboard KPI* (inspections, conformes, défaillants, taux, graphiques).
4. **Chatbot — Volume analysé** : poser *« Combien de produits ont été analysés ? »* (`STATISTICS`).
5. **Chatbot — Taux de défaillance** : poser *« Quel est le taux de défaillance ? »* (`STATISTICS`).
6. **Chatbot / Text-to-SQL — Risques** : poser *« Quels produits présentent le plus grand risque ? »* (`DATA_QUERY`) et déplier le SQL `SELECT ... LIMIT 10` vérifié.
7. **Chatbot — Prédiction ML** : poser *« Fais une prédiction ML pour WE-DEMO-001 »* (`PREDICTION`).
8. **Chatbot — Suivi contextuel XAI** : poser *« Pourquoi ce produit est-il considéré comme risqué ? »* (`EXPLANATION` résolvant automatiquement `WE-DEMO-001`).
9. **Onglet ML & SHAP** : cliquer sur le bouton **SHAP** d'une ligne du tableau pour afficher le graphique de contributions locales positives/négatives et la notice non-causale.
10. **Dashboard Copilot** : demander au chatbot *« Affiche uniquement les produits défaillants »* (`DASHBOARD_ACTION`) et observer l'application automatique du filtre dans le dashboard, puis *« Réinitialise les filtres »*.
11. **Smart Alerts** : ouvrir l'onglet *Alertes* (ou demander *« Quelles sont les alertes intelligentes ? »*) et montrer la différence entre `SENSOR_DRIFT` et `CONFIRMED_FAILURE_SPIKE`.
12. **What-if Simulation** : ouvrir *What-if* (ou demander *« Que se passe-t-il si la température augmente de 10 % ? »*) et vérifier le badge *Base de données inchangée*.
13. **RAG sourcé** : demander *« Quelle est la procédure qualité pour la surveillance thermique et les vibrations ? »* (`DOCUMENT_SEARCH`) et montrer les citations.
14. **Rapport PDF** : aller dans *Rapports & Éval IA*, cliquer sur *Générer un nouveau PDF* et le télécharger.
15. **AI Evaluation Dashboard** : cliquer sur *Lancer une évaluation réelle* pour afficher en direct Intent Accuracy, SQL Accuracy, RAG Quality, Out-of-Scope Accuracy et Latence moyenne.

## Déploiement Demo autonome (sans démarrer votre PC)
- **Base PostgreSQL + pgvector** : Neon / Supabase / Render Postgres (gratuite), initialisée avec `demo/schema.sql`.
- **Backend + ML + IA** : Render / Railway / Fly.io déployant `backend/Dockerfile` avec variables `APP_MODE=demo`, `JWT_SECRET_KEY`, `DATABASE_URL`, `DATABASE_RO_URL`, `ALLOWED_ORIGINS` (et `GEMINI_API_KEY` si souhaitée).
- **Frontend** : Vercel / Netlify / Cloudflare Pages depuis `frontend/` (`npm run build`, variable `VITE_API_BASE_URL` pointant vers l'URL du backend).
