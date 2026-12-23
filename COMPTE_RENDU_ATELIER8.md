# Compte rendu - Atelier 8 : intégrer un LLM local

**Nom :** Inass Eddhibi 
**Classe :** 5IIR, G4  
**Projet :** HousePrice_AI  


## 1. Objectif et architecture

L'application accepte une description libre d'un logement. Ollama exécute localement `qwen2.5:1.5b` et extrait les caractéristiques au format JSON. Pydantic vérifie ensuite les types et contraintes. Si tous les champs nécessaires sont présents, le pipeline de régression sauvegardé dans `models/model.joblib` estime le prix en MAD.

Le LLM interprète le texte ; il ne calcule pas le prix. La prédiction est faite par le modèle ML entraîné à l'atelier 7. Le modèle utilisé est un Random Forest (`n_estimators=150`, `max_depth=8`).

## 2. Appel à Ollama et extraction

Ollama sert à télécharger et exécuter un modèle de langage sur la machine. L'application lui envoie une requête HTTP à `http://localhost:11434/api/chat`. Le message envoyé contient l'instruction et la description ; la réponse reçue contient le JSON extrait. `stream=False` demande une réponse complète et `raise_for_status()` signale les erreurs HTTP.

Le prompt nomme les six champs attendus et demande de ne rien inventer, d'utiliser `null` si une information manque et de ne pas remplacer une valeur absente par une chaîne vide. JSON est plus facile à traiter qu'une phrase libre : le programme peut lire chaque valeur par son nom. Une réponse JSON valide n'est toutefois pas forcément exacte.

### Description complète

**Message :** « Maison à Maarif de 120 m², 3 chambres, 2 salles de bain, 10 ans, à 5,5 km du centre. »

```json
{
  "area_m2": 120,
  "bedrooms": 3,
  "bathrooms": 2,
  "age_years": 10,
  "distance_center_km": 5.5,
  "neighborhood": "Maarif"
}
```

### Description incomplète

**Message :** « Appartement de 90 m² avec 2 chambres à Casablanca. »

```json
{
  "area_m2": 90,
  "bedrooms": 2,
  "bathrooms": null,
  "age_years": null,
  "distance_center_km": null,
  "neighborhood": null
}
```

Le programme signale `bathrooms`, `age_years`, `distance_center_km` et `neighborhood` comme manquants et n'appelle pas le modèle de prédiction.

## 3. Validation avec Pydantic

`HouseFeatures` définit les types et contraintes : surface strictement positive, chambres et salles de bain entre 0 et 20, âge entre 0 et 200 ans et distance positive ou nulle. Les champs inconnus sont refusés. Une chaîne vide ou composée d'espaces pour le quartier est normalisée en `null`.

Exemple accepté :

```text
area_m2=120.0 bedrooms=3 bathrooms=2 age_years=10.0 distance_center_km=5.5 neighborhood='Maarif'
```

Exemples rejetés :

```text
area_m2=-50 : rejeté (greater_than)
bedrooms=-1 : rejeté (greater_than_equal)
distance_center_km=-2 : rejeté (greater_than_equal)
```

Pydantic vérifie la structure, les types et les contraintes déclarées. Il ne peut pas vérifier que l'information décrite est vraie. Une valeur inventée mais plausible peut donc passer la validation. En cas de champ absent ou de valeur non conforme, il faut corriger la saisie ou demander une précision et ne pas lancer la prédiction.

## 4. Prédiction immobilière

Pour la description complète ci-dessus, le programme a affiché les six caractéristiques validées puis :

```text
Prix estimé : 1,678,769.43 MAD
```

Le modèle chargé est le pipeline complet sauvegardé pendant l'atelier 7. Il reçoit exactement `area_m2`, `bedrooms`, `bathrooms`, `age_years`, `distance_center_km` et `neighborhood`, c'est-à-dire les variables utilisées à l'entraînement. Une variable différente ou absente pourrait rendre les données incompatibles ou produire une prédiction incohérente.

## 5. Expérimentations et limites

### Formulations différentes

Les deux messages ont été envoyés à Ollama. Les valeurs extraites étaient identiques, sauf pour la distance :

| Formulation | Distance extraite | Temps |
|---|---:|---:|
| « ... à 5,5 km du centre » | 5,5 km | 5,71 s |
| « ... cinq kilomètres et demi du centre » | 0,8333 km | 6,39 s |

Le LLM a mal interprété la seconde formulation. Cela montre qu'une extraction structurée peut rester erronée ; une vérification par l'utilisateur est utile avant une décision importante.

### Informations manquantes

Pour « Je cherche un appartement de 90 m² avec deux chambres à Casablanca », le modèle n'a pas fourni les salles de bain, l'âge, la distance au centre ni le quartier exact. La prédiction est donc bloquée. « Une grande maison familiale dans un quartier calme » ne donne pas non plus de valeurs fiables pour les champs requis ; il faut demander des précisions plutôt que les inventer.

### Température

Même message complet envoyé trois fois pour chaque température :

| Essai | Température | Réponse du quartier | Temps |
|---:|---:|---|---:|
| 1 | 0 | Maarif | 5,66 s |
| 2 | 0 | Maarif | 5,28 s |
| 3 | 0 | Maarif | 5,82 s |
| 1 | 1 | chaîne vide | 5,34 s |
| 2 | 1 | `null` | 5,02 s |
| 3 | 1 | Maarif | 5,22 s |

Les autres champs étaient identiques dans ces six essais. À température 0, les extractions étaient identiques ; à température 1, le quartier a varié et a parfois été omis. Les temps moyens observés étaient respectivement de 5,59 s et 5,19 s. Cet échantillon de trois essais ne permet pas de conclure que la température 1 est plus rapide ; la température affecte surtout la variabilité.

### Gestion des erreurs

Une erreur de connexion à Ollama est signalée clairement par l'application. Le test automatisé simule une `ConnectionError` et vérifie que le message « Impossible de contacter Ollama » est affiché. Les valeurs négatives sont rejetées par Pydantic avant l'appel à la prédiction.

## 6. Tests réalisés

Commande exécutée :

```powershell
python -m unittest app.test_schemas app.test_main -v
```

Résultat : **7 tests réussis**. Les tests couvrent les valeurs valides et invalides, les champs inconnus, le quartier vide, le blocage de la prédiction quand une donnée manque, le transfert des bonnes colonnes au modèle et la gestion d'une erreur de connexion.

La syntaxe Python a été vérifiée avec `py_compile`. `dvc status` indique que les données et le pipeline sont à jour. L'intégration réelle Ollama → Pydantic → modèle ML a aussi produit la prédiction ci-dessus.

## 7. Questions de synthèse

1. **LLM et modèle ML numérique :** le LLM comprend et transforme du texte ; le modèle ML spécialisé utilise des variables structurées pour estimer un nombre.
2. **Pourquoi JSON ?** Il fournit des champs nommés et des valeurs exploitables directement par le programme.
3. **Pourquoi Pydantic ?** Pour contrôler les types, les champs attendus et les contraintes avant la prédiction.
4. **Une donnée acceptée est-elle forcément correcte ?** Non. Elle peut respecter le schéma tout en étant fausse ou mal extraite.
5. **Rôle d'Ollama :** exécuter le LLM localement et fournir une API HTTP à l'application.
6. **Pourquoi reprendre les variables d'entraînement ?** Le pipeline attend les mêmes caractéristiques et le même schéma que ceux appris pendant l'entraînement.
7. **Risque d'une caractéristique inventée :** le modèle ML peut produire un prix trompeur à partir d'une donnée fausse mais valide.
8. **Intérêt et limites du local :** le texte n'est pas envoyé à un fournisseur externe dans cette configuration. Il faut néanmoins protéger la machine ; le modèle peut être lent, se tromper ou manquer d'informations. La prédiction reste limitée par les données synthétiques et la qualité du modèle.

## 8. Captures à joindre au dépôt

Les captures exigées par l'énoncé ne sont pas incluses dans ce compte rendu. Avant de le remettre, enregistrer :

- une capture de `ollama list` montrant `qwen2.5:1.5b` ;
- une capture de `python -m app.main` montrant une description complète et le prix estimé.

Les captures peuvent être placées dans `captures/` et ajoutées au dépôt avec le compte rendu.

## Conclusion

L'application relie maintenant extraction locale par LLM, validation Pydantic et estimation par le pipeline ML existant. Les essais montrent l'importance de traiter les informations manquantes et de vérifier les extractions : le LLM peut modifier ou mal interpréter une valeur, et une validation de schéma ne garantit pas sa véracité. Le prix affiché est une estimation pédagogique fondée sur un jeu de données synthétique, pas une expertise immobilière.
