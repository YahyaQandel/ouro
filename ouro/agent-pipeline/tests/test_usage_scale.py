import tempfile
import tracemalloc
import unittest
from pathlib import Path

from lib.agentpipeline import usage
from tests.fixtures import (assistant_line as A, dispatch_line as D,
                            usage_of as U, user_result_line as R, write_jsonl)


class Scale(unittest.TestCase):
    def test_50k_lines_bounded_memory(self):
        recs = [D()]
        for i in range(25_000):
            recs.append(A(f"m{i}", U(1, 2, 3, 4)))
            recs.append(R(50))
        with tempfile.TemporaryDirectory() as d:
            p = write_jsonl(Path(d) / "s" / "subagents" / "agent-a1.jsonl", recs)
            del recs
            tracemalloc.start()
            u = usage.parse_file(p)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
        self.assertEqual(u.turns, 25_000)
        self.assertLess(peak, 20 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
