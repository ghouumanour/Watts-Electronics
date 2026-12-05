# Méthodologie Machine Learning, SHAP et Simulations What-if (Demo)

## 1. Modèle de Prédiction Demo
- Le modèle de démonstration repose sur un `Pipeline` Scikit-learn (imputation médiane/fréquente, standardisation numérique, encodage One-Hot des variables catégorielles) suivi d'un classifieur **XGBoost (`XGBClassifier`)**.
- Il est entraîné exclusivement sur des données synthétiques (`DEMO_SEED=42`) pour illustrer le fonctionnement de la plateforme devant un jury. Ses métriques ne représentent pas les performances d'un modèle industriel réel.

## 2. Explainable AI avec SHAP
- Les explications locales et globales sont calculées mathématiquement via **`shap.TreeExplainer`**.
- **Contribution positive (+)** : la valeur observée de cette variable pousse la prédiction du modèle vers un risque plus élevé de défaillance.
- **Contribution négative (-)** : la valeur observée réduit le score de risque estimé par le modèle.
- **Limite importante** : les valeurs SHAP mesurent la contribution statistique des variables dans le modèle appris. Elles ne constituent **jamais** une preuve directe de causalité physique sans validation ingénieur.

## 3. Simulations What-if
- Une simulation What-if modifie virtuellement une ou plusieurs variables d'entrée (ex. réduction de la température de 10 % ou baisse de l'âge de maintenance) en mémoire vive.
- Aucune donnée de la base n'est modifiée lors d'une simulation.
- Le résultat montre comment le modèle ML réagit à ces nouvelles valeurs ; il s'agit d'une estimation prédictive et non d'une garantie causale.
