import contextlib
import io
import unittest
from unittest.mock import patch

import requests

from app.main import REQUIRED_FIELDS, main
from app.schemas import HouseFeatures


class MainTests(unittest.TestCase):
    def setUp(self):
        self.complete = HouseFeatures(
            area_m2=120,
            bedrooms=3,
            bathrooms=2,
            age_years=10,
            distance_center_km=5.5,
            neighborhood="Maarif",
        )

    def run_main(self, features):
        output = io.StringIO()
        feature_mock = (
            patch("app.main.extract_features", side_effect=features)
            if isinstance(features, BaseException)
            else patch("app.main.extract_features", return_value=features)
        )
        with (
            patch("builtins.input", return_value="description"),
            feature_mock,
            contextlib.redirect_stdout(output),
        ):
            main()
        return output.getvalue()

    def test_complete_description_runs_prediction(self):
        with patch("app.main.model.predict", return_value=[1250000]) as predict:
            output = self.run_main(self.complete)

        self.assertEqual(list(predict.call_args.args[0].columns), REQUIRED_FIELDS)
        self.assertIn("1,250,000.00 MAD", output)

    def test_missing_neighborhood_skips_prediction(self):
        incomplete = self.complete.model_copy(update={"neighborhood": None})
        with patch("app.main.model.predict") as predict:
            output = self.run_main(incomplete)

        predict.assert_not_called()
        self.assertIn("neighborhood", output)

    def test_ollama_connection_error_is_reported(self):
        error = requests.ConnectionError("Ollama is unavailable")
        output = self.run_main(error)
        self.assertIn("Impossible de contacter Ollama", output)


if __name__ == "__main__":
    unittest.main()
