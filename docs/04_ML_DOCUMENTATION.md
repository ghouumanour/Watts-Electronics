# 04 — Documentation Machine Learning & SHAP — Watts AI Copilot

> **Avertissement** : Le modèle ML décrit ci-dessous est un **modèle de démonstration** entraîné exclusivement sur des données synthétiques (`DEMO_SEED=42`). Ses performances ne reflètent en aucun cas celles d'un modèle industriel réel de Watts Electronics.

## 1. Jeu de variables d'entrée (12 features)
Ordre strict vérifié par `MLService._validate_and_frame` (`ai_engine/ml/pipeline.py`) :
- **10 variables numériques** :
  1. `temperature_c` (°C)
  2. `vibration_mms` (mm/s)
  3. `voltage_v` (V)
  4. `current_a` (A)
  5. `humidity_pct` (%)
  6. `cycle_time_sec` (s)
  7. `solder_quality_score` (0–100)
  8. `ambient_noise_db` (dB)
  9. `operating_hours` (h)
  10. `maintenance_age_days` (jours)
- **2 variables catégorielles** :
  11. `category` (`Power Modules`, `Smart Sensors`, `Motor Controllers`, `IoT Gateways`, `Safety Relays`)
  12. `line_code` (`LINE-A`, `LINE-B`, `LINE-C`, `LINE-D`)

## 2. Pipeline de Préprocessing et Algorithme
- **Préprocessing (`ColumnTransformer`)** :
  - Numérique : `SimpleImputer(strategy="median")` -> `StandardScaler()`
  - Catégoriel : `SimpleImputer(strategy="most_frequent")` -> `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`
- **Classifieur** : `XGBClassifier` (`n_estimators=150`, `max_depth=4`, `learning_rate=0.06`, `subsample=0.85`, `colsample_bytree=0.85`, `random_state=42`).
- **Validation** : découpage stratifié 80 % entraînement / 20 % test + validation croisée stratifiée 5 folds (`ROC-AUC`).
- **Seuil de décision** : configurable via `ML_THRESHOLD` (par défaut `0.50`) ou par requête `/api/v1/ml/predict`.

## 3. Explainable AI avec SHAP (`TreeExplainer`)
- `ShapService` (`ai_engine/explainability/shap_service.py`) utilise `shap.TreeExplainer` sur le modèle `XGBClassifier` entraîné.
- Les contributions des colonnes encodées One-Hot sont agrégées par variable métier parente (`category`, `line_code`).
- **Règle d'interprétation** : les contributions positives (`+`) augmentent le score de risque prédit ; les contributions négatives (`-`) le réduisent. SHAP reflète l'influence dans le modèle et ne constitue **jamais** une preuve de causalité physique.

## 4. Métriques mesurées lors du dernier entraînement local
Résultats mesurés sur le jeu synthétique (`DEMO_SEED=42`, `dataset_size = 1200`, `train = 960`, `test = 240`, taux positif = `22.25 %`, seuil = `0.50`) :
- **Version du modèle** : `xgb-demo-v1.0`
- **Accuracy (test)** : `0.7833`
- **Precision (test)** : `0.5094`
- **Recall (test)** : `0.5094`
- **F1-Score (test)** : `0.5094`
- **ROC-AUC (test)** : `0.7781`
- **ROC-AUC (Validation croisée stratifiée 5-fold)** : `0.8113` (± `0.0297`)
- **Matrice de confusion (test)** : `[[161, 26], [26, 27]]`
