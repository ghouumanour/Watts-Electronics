# Guide de Sécurité et Architecture Text-to-SQL (Demo)

## 1. Isolation Fail-Closed
- La variable `APP_MODE=demo` active le mode de démonstration isolé.
- Au démarrage, le backend vérifie que les URL de base de données et répertoires de modèles/documents ne correspondent à aucun motif Production interdit.

## 2. Sécurité des Requêtes Text-to-SQL
- Toute requête SQL générée en langage naturel est analysée en arbre syntaxique (AST) avec **`sqlglot`**.
- Seules les instructions **`SELECT`** simples sur la liste blanche des 6 tables analytiques (`production_lines`, `products`, `batches`, `quality_inspections`, `ml_predictions`, `smart_alerts`) sont autorisées.
- Les ordres `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, requêtes multiples (`;`) et accès aux tables sensibles (`users`, `chat_sessions`, `rag_chunks`) sont bloqués.
- L'exécution s'effectue via un compte base de données **`READ-ONLY`** avec un délai maximal (`statement_timeout`) et une limite maximale de lignes (`LIMIT 100`).

## 3. Sécurité du Dashboard Copilot
- Le Copilot n'exécute jamais de code JavaScript généré par le LLM.
- Seules des actions prédéfinies et validées par le backend (filtrage statut, catégorie, risque minimum, période, réinitialisation, changement d'onglet) sont transmises au frontend.
