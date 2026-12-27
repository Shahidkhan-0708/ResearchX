import os
import unittest
from unittest.mock import patch

from validation import RateLimiter, require_env, validate_query


class ValidateQueryTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_query({"query": "  hello  "}), "hello")

    def test_missing_query(self):
        with self.assertRaises(ValueError):
            validate_query({})

    def test_non_dict_payload(self):
        with self.assertRaises(ValueError):
            validate_query("hello")

    def test_too_long(self):
        with self.assertRaises(ValueError):
            validate_query({"query": "x" * 4001})


class RequireEnvTests(unittest.TestCase):
    def test_missing_raises_with_names(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                require_env(["GROQ_API_KEY", "SERPER_API_KEY"])
        self.assertIn("GROQ_API_KEY", str(ctx.exception))


class RateLimiterTests(unittest.TestCase):
    def test_blocks_after_limit(self):
        limiter = RateLimiter(max_requests=2, window_seconds=60)
        self.assertTrue(limiter.allow("1.2.3.4", now=0))
        self.assertTrue(limiter.allow("1.2.3.4", now=1))
        self.assertFalse(limiter.allow("1.2.3.4", now=2))
        self.assertTrue(limiter.allow("1.2.3.4", now=61))


if __name__ == "__main__":
    unittest.main()
