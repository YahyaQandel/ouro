import unittest

from lib.agentpipeline import usage


class Cost(unittest.TestCase):
    def test_weighted_fixed_numbers(self):
        # 1000*1 + 10000*0.1 + 400*1.25 + 100*5 = 3000
        self.assertEqual(usage.weighted(
            {"input": 1000, "cache_read": 10000, "cache_write": 400, "output": 100}),
            3000.0)

    def test_weights_constant(self):
        self.assertEqual(usage.WEIGHTS, {"input": 1.0, "cache_read": 0.1,
                                         "cache_write": 1.25, "output": 5.0})

    def test_human(self):
        self.assertEqual(usage.human(950), "950")
        self.assertEqual(usage.human(12_300), "12.3k")
        self.assertEqual(usage.human(10_700_000), "10.7M")


if __name__ == "__main__":
    unittest.main()
