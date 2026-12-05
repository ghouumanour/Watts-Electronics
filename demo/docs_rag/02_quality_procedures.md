# Procédures Qualité Industrielles (Corpus Générique de Démonstration)

## 1. Surveillance Thermique et Électronique
- **Température nominale en test sous charge (`temperature_c`)** : plage cible 45 °C à 70 °C.
- Au-delà de **75 °C**, le risque de dérive thermique (`THERMAL_DRIFT`) augmente sensiblement sur les modules de puissance (`Power Modules`) et les variateurs (`Motor Controllers`).
- Action préventive recommandée : vérifier les dissipateurs, le flux d'air du banc de test et recalibrer la sonde thermique.

## 2. Vibrations et Contraintes Mécaniques
- **Vibration nominale (`vibration_mms`)** : < 3.0 mm/s RMS.
- Entre **3.0 et 4.5 mm/s**, programmer un contrôle des fixations du convoyeur.
- Au-delà de **4.5 mm/s**, risque élevé d'anomalie `VIBRATION_SPIKE` pouvant endommager les soudures.

## 3. Qualité de Brasage et Maintenance Préventive
- **Score qualité de soudure (`solder_quality_score`)** : mesuré par inspection optique automatisée sur une échelle de 0 à 100. Un score inférieur à **70** est associé à des défauts `SOLDER_DEFECT`.
- **Ancienneté depuis dernière maintenance (`maintenance_age_days`)** : la maintenance préventive standard sur ligne CMS est planifiée tous les **30 jours**. Au-delà de **45 jours**, les dérives mécaniques et thermiques deviennent plus fréquentes.

## 4. Stabilité Électrique
- La tension d'essai nominale (`voltage_v`) est de **230 V ± 8 V** (plage 222 V à 238 V). Des écarts répétés hors de cette plage déclenchent l'alerte `VOLTAGE_INSTABILITY`.
