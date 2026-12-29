import unittest

from scripts.token_accounting import TokenUsage


class TokenUsageTest(unittest.TestCase):

    def test_total_tokens(self):
        usage = TokenUsage(24, 14, 0)
        self.assertEqual(38, usage.total_tokens)

    def test_uncached_tokens(self):
        usage = TokenUsage(24, 14, 23)
        self.assertEqual(1, usage.uncached_input_tokens)

    def test_cache_hit_ratio(self):
        usage = TokenUsage(24, 14, 23)
        self.assertAlmostEqual(23 / 24, usage.cache_hit_ratio)

    def test_missing_cache_metrics(self):
        usage = TokenUsage(24, 14)
        self.assertIsNone(usage.cache_hit_ratio)
        self.assertIsNone(usage.uncached_input_tokens)

    def test_zero_input_tokens(self):
        usage = TokenUsage(0, 0, 0)
        self.assertEqual(0, usage.total_tokens)
        self.assertIsNone(usage.cache_hit_ratio)

    def test_negative_tokens_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(-1, 14, 0)

    def test_invalid_output_type_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(24, "14", 0)

    def test_excessive_cached_tokens_rejected(self):
        with self.assertRaises(ValueError):
            TokenUsage(24, 14, 25)

    def test_reported_total_matches(self):
        usage = TokenUsage(24, 14, 23)
        usage.validate_reported_total(38)

    def test_inconsistent_total_rejected(self):
        usage = TokenUsage(24, 14, 23)

        with self.assertRaises(ValueError):
            usage.validate_reported_total(100)


if __name__ == "__main__":
    unittest.main()
