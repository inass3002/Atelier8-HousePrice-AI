import unittest

from pydantic import ValidationError

from app.schemas import HouseFeatures


class HouseFeaturesTests(unittest.TestCase):
    def setUp(self):
        self.good = {
            "area_m2": 120,
            "bedrooms": 3,
            "bathrooms": 2,
            "age_years": 10,
            "distance_center_km": 5.5,
            "neighborhood": "Maarif",
        }

    def test_valid_features_are_accepted(self):
        features = HouseFeatures.model_validate(self.good)
        self.assertEqual(features.neighborhood, "Maarif")

    def test_negative_area_is_rejected(self):
        with self.assertRaises(ValidationError):
            HouseFeatures.model_validate({**self.good, "area_m2": -50})

    def test_blank_neighborhood_is_treated_as_missing(self):
        features = HouseFeatures.model_validate(
            {**self.good, "neighborhood": "   "}
        )
        self.assertIsNone(features.neighborhood)

    def test_unexpected_fields_are_rejected(self):
        with self.assertRaises(ValidationError):
            HouseFeatures.model_validate({**self.good, "price": 1000000})


if __name__ == "__main__":
    unittest.main()