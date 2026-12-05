# 01 — Présentation du Projet (Watts AI Copilot)

## 1. Contexte et Objectif
**Watts AI Copilot** est une plateforme intelligente d'analyse des données industrielles, de suivi qualité et de maintenance prédictive conçue dans le cadre d'un Projet de Fin d'Études (PFE).

Elle permet à un utilisateur qualité ou production de :
1. Visualiser les indicateurs de performance (KPI) et les tendances de production.
2. Consulter des prédictions Machine Learning de risque de défaillance produit.
3. Comprendre les facteurs explicatifs via Explainable AI (SHAP).
4. Interroger les données en français via **Text-to-SQL** sécurisé.
5. Rechercher des réponses sourcées dans la documentation métier via **RAG**.
6. Piloter les filtres du dashboard en langage naturel (**Dashboard Copilot**).
7. Surveiller les dérives statistiques via les **Smart Alerts**.
8. Simuler des modifications virtuelles de paramètres (**What-if Simulation**) sans altérer les données.
9. Générer automatiquement des **rapports PDF** fondés sur des calculs réels.
10. Mesurer objectivement la qualité du système via un tableau **AI Evaluation**.

## 2. Périmètre et Confidentialité
Cette implémentation fonctionne en mode autonome **Demo** sur un jeu de données industrielles **100 % synthétiques** (produits électroniques fictifs : capteurs industriels, cartes de puissance, variateurs, alimentations, modules IoT).  
Aucune donnée réelle, aucun schéma interne confidentiel et aucune clé de production de Watts Electronics ne figurent dans ce projet.

## 3. Architecture des 3 Environnements
- **Environnement A — Développement Local** : poste de travail (`C:\Users\DELL\Downloads\watts`), PostgreSQL + pgvector local, `.env` local non versionné.
- **Environnement B — GitHub** : code source, scripts synthétiques, tests, Docker et documentation uniquement.
- **Environnement C — Démonstration Professeur** : déploiement hébergé autonome avec sa propre base synthétique, son modèle Demo et ses variables d'environnement isolées.
