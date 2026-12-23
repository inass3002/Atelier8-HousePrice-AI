from pathlib import Path

import joblib
import pandas as pd
import requests
from pydantic import ValidationError

from app.nlp import extract_features

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "model.joblib"
model = joblib.load(MODEL_PATH)

REQUIRED_FIELDS = [
    "area_m2", "bedrooms", "bathrooms",
    "age_years", "distance_center_km", "neighborhood"
]


def main():
    message = input("Décrivez le logement : ")
    try:
        features = extract_features(message)
    except requests.exceptions.RequestException as error:
        print("\nImpossible de contacter Ollama :", error)
        return
    except ValidationError as error:
        print("\nLes caractéristiques extraites ne sont pas valides :", error)
        return

    values = features.model_dump()
    print("\nCaractéristiques extraites et validées :")
    print(values)

    missing = [name for name in REQUIRED_FIELDS if values.get(name) is None]
    if missing:
        print("\nInformations manquantes :", ", ".join(missing))
        print("Complétez la description avant la prédiction.")
        return

    X = pd.DataFrame([values], columns=REQUIRED_FIELDS)
    prediction = model.predict(X)[0]
    print(f"\nPrix estimé : {prediction:,.2f} MAD")


if __name__ == "__main__":
    main()