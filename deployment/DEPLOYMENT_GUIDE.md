# Guide de Déploiement — Environnements Local, GitHub & Demo Professeur

## 1. Environnement A — Local Windows (Docker Compose recommandé)
1. Copier `.env.example` vers `.env` et renseigner un `JWT_SECRET_KEY` aléatoire (>= 32 caractères).
2. Démarrer Docker Desktop.
3. Depuis `C:\Users\DELL\Downloads\watts` :
   ```bat
   docker-compose up --build
   ```
4. Accès local :
   - Frontend : `http://localhost:3000`
   - API FastAPI + Swagger : `http://localhost:8000/docs`

## 2. Environnement B — GitHub (Checklist pré-push obligatoire)
Avant tout `git push` :
1. Exécuter l'audit sécurité automatisé :
   ```bat
   backend\.venv\Scripts\python.exe backend\scripts\audit_repo_security.py
   ```
2. Vérifier `git status` : aucun `.env`, `.db`, `.sqlite`, `.csv`, `.pkl`, `.joblib`.
3. Exécuter la suite complète de tests :
   ```bat
   backend\.venv\Scripts\python.exe -m pytest backend\tests -v
   cd frontend && npm test && npm run build
   ```

## 3. Environnement C — Demo Professeur (Hébergement autonome)
Architecture gratuite / budget étudiant recommandée :
- **Base PostgreSQL + pgvector** : Neon, Supabase ou Render PostgreSQL (exécuter `demo/schema.sql`).
- **Backend + IA** : Render Web Service / Railway / Koyeb avec `backend/Dockerfile`.
  - Variables d'environnement obligatoires côté hébergeur :
    - `APP_MODE=demo`
    - `JWT_SECRET_KEY=<secret aléatoire 64 caractères>`
    - `DATABASE_URL=<URL PostgreSQL applicative Demo>`
    - `DATABASE_RO_URL=<URL PostgreSQL rôle watts_demo_ro READ-ONLY>`
    - `ALLOWED_ORIGINS=https://<votre-frontend>.vercel.app`
    - `LLM_PROVIDER=auto` (et `GEMINI_API_KEY` si vous souhaitez l'activation Gemini sur données synthétiques)
- **Frontend SPA** : Vercel / Netlify (racine `frontend/`, build `npm run build`, sortie `dist`, variable `VITE_API_BASE_URL=https://<votre-backend>/api/v1`).
