import unittest

try:
    from scripts.build_content import trial_facet_keys
except ModuleNotFoundError:
    from build_content import trial_facet_keys


class TrialFacetTests(unittest.TestCase):
    def test_preserves_empty_source_as_uncategorized(self):
        self.assertEqual(trial_facet_keys([]), [])

    def test_matches_historical_spelling(self):
        self.assertIn("teren", trial_facet_keys(["orjentowanie się w terenie"]))

    def test_combined_source_label_can_map_to_multiple_facets(self):
        self.assertEqual(
            trial_facet_keys(["Zręczność siła mięśni"]),
            ["sprawnosc", "zrecznosc"],
        )

    def test_source_case_does_not_change_category(self):
        self.assertEqual(trial_facet_keys(["Pomysłowość"]), trial_facet_keys(["pomysłowość"]))

    def test_complex_trait_set_exposes_practical_filters(self):
        categories = trial_facet_keys(
            ["Rzetelność", "tropienie", "pomysłowość", "wytrzymałość na trud"]
        )
        self.assertEqual(
            categories,
            ["pomyslowosc", "sprawnosc", "teren", "odpowiedzialnosc"],
        )


if __name__ == "__main__":
    unittest.main()
