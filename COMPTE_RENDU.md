# TP7 : suivre les expériences avec MLflow et versionner les données avec DVC

**Nom :** Inass Eddhibi   **Classe :** 5IIR, G4
**Environnement :** Windows 11, Python 3.11.9, MLflow 3.18.1, DVC 3.67.1, Git 2.54. Jeu de données synthétique : 600 logements.

## Étape 2 : serveur MLflow

1. **Que stockent `mlflow.db` et `mlartifacts` ?** `mlflow.db` (SQLite) stocke les informations des essais : expériences, Runs, paramètres, métriques, tags et registre des modèles. `mlartifacts` stocke les fichiers produits, ici les modèles.
2. **Sans le serveur ?** `train.py` pointe sur `http://127.0.0.1:5000` : la connexion échoue dès `set_experiment`, le script s'arrête avec une erreur et rien n'est entraîné ni enregistré.

## Étape 3 : premier Run

| À observer | Ce que je vois |
|---|---|
| Identifiant du Run | `74e09d132c7c4c52baf6822b89ef5743` |
| Paramètres | model_type=random_forest, n_estimators=100, max_depth=8, random_state=42, test_size=0.2, dataset_rows=600 |
| Métriques | mae_mad=87 122,54 ; rmse_mad=105 467,88 ; r2=0,9796 |
| Artefact | `houseprice_model` |

1. **Experiment et Run :** l'Experiment (`HousePrice-AI`) regroupe les essais d'un même objectif ; un Run est une exécution de l'entraînement.
2. **Exemples :** paramètre `max_depth=8` ; métrique `rmse_mad` ; artefact `houseprice_model`.
3. **Mieux qu'un `model.joblib` seul :** on sait avec quels réglages et quels résultats le modèle a été produit, et on peut comparer les essais sans écraser les précédents.

## Étape 4 : comparaison de 4 configurations

| Run | Modèle | n_estimators / max_depth | MAE (DH) | RMSE (DH) | R² |
|---|---|---|---|---|---|
| 1 | random_forest | 100 / 8 | 87 122,54 | 105 467,88 | 0,9796 |
| 2 | linear | sans objet | 67 834,38 | 86 989,54 | 0,9861 |
| 3 | random_forest | 50 / 4 | 104 198,10 | 125 556,95 | 0,9711 |
| 4 | random_forest | 200 / 12 | 86 229,56 | 104 347,85 | 0,9801 |

![Comparaison des 4 Runs dans MLflow](captures/comparaison_runs.png)

1. **Meilleur Run :** le Run 2 (régression linéaire), avec le plus petit RMSE ; il est aussi le meilleur en MAE et en R².
2. **Plus complexe = meilleur ?** Non. La régression linéaire bat les trois forêts. La relation entre les variables et le prix est probablement proche du linéaire sur ces données synthétiques.
3. **Avec le seul dernier `model.joblib` :** il manquerait les réglages, les métriques, la version des données et du code, et les essais précédents.

## Étape 5 : Model Registry

```
Modèle enregistré : HousePriceRegressor, version 1
Alias champion -> version 1
```

![Model Registry avec l'alias champion](captures/model_registry.png)

1. **Champion :** le Run `929e3cf75a7743f9af2d0e63b066437c`, la régression linéaire et non le Random Forest.
2. **Si on relance le script :** il enregistre une nouvelle version (2) du même modèle et déplace l'alias `champion` sur elle, même si c'est le même Run.

## Étape 6 : version 2 des données

| Version | md5 | Taille | Premier prix (DH) | Commit |
|---|---|---|---|---|
| v1 | `56033209ca588e32bde6947e43ffcaae` | 19 077 | 2 248 977 | `63c1cde` |
| v2 (+5 %) | `06c6e5112bb666f04143c96a8fe5339a` | 19 690 | 2 361 426 | `8fff1a9` |

1. **Dans le fichier `.dvc` :** l'empreinte `md5` et la taille ont changé.
2. **Pourquoi les Runs précédents ne valent pas pour la v2 :** ils ont été entraînés et évalués sur les anciens prix ; avec +5 %, leurs erreurs en DH ne sont plus comparables et les modèles sous-estimeraient les prix.

## Étape 7 : restauration de la version 1 (preuve)

```
> git checkout 63c1cde -- data/raw/house_prices.csv.dvc
> dvc checkout data/raw/house_prices.csv.dvc
> md5 de data/raw/house_prices.csv
56033209ca588e32bde6947e43ffcaae
> deux premières lignes
area_m2,bedrooms,bathrooms,age_years,distance_center_km,neighborhood,price_mad
193,7,4,33,9.1,Sidi Maarouf,2248977
```

Retour ensuite à la version 2 (md5 `06c6e511…`, premier prix 2 361 426).

1. **Sans Internet :** les deux versions sont dans le cache local `.dvc/cache`.
2. **En équipe :** configurer un stockage partagé (`dvc remote add`), envoyer les données avec `dvc push` ; les autres font `git pull` puis `dvc pull`.

## Étape 8 : pipeline DVC

```
> dvc dag
+-------------------------------+
| data\raw\house_prices.csv.dvc |
+-------------------------------+
                *
                *
                *
            +-------+
            | train |
            +-------+
```

| Action | Résultat |
|---|---|
| Premier `dvc repro` | l'étape `train` s'exécute, `dvc.lock` est créé |
| Deuxième `dvc repro` | `Stage 'train' didn't change, skipping` |
| `n_estimators: 150` puis `dvc status` | `modified: n_estimators` |
| `dvc repro` | l'étape est rejouée |
| `dvc params diff` | n_estimators : 100 → 150 |

`dvc metrics show` : MAE 91 952,45 ; RMSE 110 916,40 ; R² 0,9796 (sur les données v2).

1. **Déclencheur :** un changement d'une dépendance (données, code), d'un paramètre ou d'une sortie par rapport à `dvc.lock`.
2. **`dvc.lock` :** il mémorise les empreintes et les valeurs des paramètres de la dernière exécution.
3. **`dvc repro` ou `python src/train.py` :** `dvc repro` ne rejoue que si nécessaire et met à jour `dvc.lock` ; le lancement manuel s'exécute toujours et ne laisse aucune trace dans DVC.

## Étape 9 : traçabilité et synthèse

| Run ID (MLflow) | Empreinte du dataset (DVC) | Commit Git |
|---|---|---|
| `f9c53c6867164b908a1504d350ac88e5` | `06c6e5112bb666f04143c96a8fe5339a` | `2ad08a8` |

1. **Rôles :** Git = historique du code, des réglages et des pointeurs ; DVC = versions des données et du modèle, et pipeline ; MLflow = suivi des Runs et registre des modèles.
2. **Retrouver un vieux Run :** chercher son identifiant dans l'historique (`git log -S <run_id> -- metrics/metrics.json`), revenir à ce commit (`git checkout`), puis `dvc checkout` pour les données ; les réglages sont dans `params.yaml`, `dvc.lock` et MLflow. Cela ne marche que si `metrics.json` a été commité pour ce Run.
3. **Le meilleur R² suffit-il ?** Non. Ici il vient d'un seul découpage test sur 600 logements synthétiques. Il faut aussi regarder l'erreur en DH, les erreurs par quartier, la qualité et la dérive des données.
4. **Relier un Run à ses données :** une métrique n'a de sens que pour des données précises ; sans ce lien on ne peut ni comparer ni reproduire.
