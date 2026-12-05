# Guide des Définitions KPI — Plateforme Demo Watts AI Copilot

## 1. Indicateurs Qualité Principaux
- **Nombre de produits analysés (`total_inspections`)** : nombre total d'inspections qualité enregistrées sur la période et les filtres sélectionnés.
- **Nombre de produits conformes (`conforming_count`)** : nombre d'inspections dont le statut final est `CONFORME` (`is_defective = false`).
- **Nombre de produits défaillants (`defective_count`)** : nombre d'inspections dont le statut final est `DEFAILLANT` (`is_defective = true`).
- **Taux de défaillance (`failure_rate_pct`)** : pourcentage égal à `(defective_count / total_inspections) * 100`. Un taux inférieur à 10 % est considéré nominal ; entre 10 % et 18 % en zone de vigilance ; au-delà de 18 % en situation critique nécessitant une vérification de ligne.

## 2. Indicateurs Prédictifs (Machine Learning)
- **Probabilité de défaillance (`failure_probability`)** : score entre 0.0 et 1.0 estimé par le modèle XGBoost de démonstration.
- **Taux de prédiction positive (`ml_positive_rate_pct`)** : part des inspections analysées pour lesquelles `failure_probability >= threshold` (seuil par défaut : 0.50).
- **Niveaux de risque** :
  - `LOW` : probabilité < 0.35
  - `MEDIUM` : 0.35 <= probabilité < 0.60
  - `HIGH` : 0.60 <= probabilité < 0.80
  - `CRITICAL` : probabilité >= 0.80

## 3. Distinction Anomalie Statistique vs Défaillance Confirmée
- Une **anomalie statistique (`STATISTICAL_ANOMALY`)** signale une dérive inhabituelle d'un capteur (ex. hausse de température moyenne ou pic de vibration sur une fenêtre récente) avant même qu'un défaut massif ne soit constaté.
- Une **défaillance confirmée (`CONFIRMED_FAILURE_SPIKE`)** indique que la proportion réelle de pièces rejetées `DEFAILLANT` dépasse le seuil d'alerte configuré.
