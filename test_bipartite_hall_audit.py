import ast
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from bipartite_hall_audit import analyze

MODULE = Path(__file__).with_name("bipartite_hall_audit.py")


def brute_maximum(rows):
    """Exhaust partial assignments by their exact used-column bitmask."""
    used = {0}
    for row in rows:
        used |= {mask | (1 << v) for mask in used for v in row if not mask & (1 << v)}
    return max(bin(mask).count("1") for mask in used)


class AuditTests(unittest.TestCase):
    def compare_brute(self, rows):
        n = len(rows)
        result = analyze(rows)
        sets = [set(row) for row in rows]
        perfect = [
            p for p in itertools.permutations(range(n))
            if all(v in sets[u] for u, v in enumerate(p))
        ]
        chosen = result["matching"]
        self.assertEqual(len(chosen), n)
        self.assertTrue(all(v is None or v in sets[u] for u, v in enumerate(chosen)))
        used = [v for v in chosen if v is not None]
        self.assertEqual(len(used), len(set(used)))

        if perfect:
            self.assertEqual(result["status"], "perfect")
            self.assertIn(tuple(chosen), perfect)
            expected = [sorted({p[u] for p in perfect}) for u in range(n)]
            self.assertEqual(result["allowed"], expected)
            self.assertEqual(result["forced"], [
                [u, row[0]] for u, row in enumerate(expected) if len(row) == 1
            ])
        else:
            self.assertEqual(result["status"], "hall_deficient")
            self.assertEqual(len(used), brute_maximum(rows))
            rows_s = result["rows"]
            self.assertEqual(rows_s, sorted(set(rows_s)))
            self.assertTrue(all(0 <= u < n for u in rows_s))
            neighbors = sorted(set().union(*(sets[u] for u in rows_s)))
            self.assertEqual(result["neighbors"], neighbors)
            deficiency = len(rows_s) - len(neighbors)
            self.assertEqual(result["deficiency"], deficiency)
            self.assertEqual(deficiency, n - len(used))
            self.assertGreater(deficiency, 0)

    def test_exhaustive_through_four(self):
        total = 0
        for n in range(5):
            patterns = [tuple(v for v in range(n) if mask & (1 << v))
                        for mask in range(1 << n)]
            for rows in itertools.product(patterns, repeat=n):
                self.compare_brute(rows)
                total += 1
        self.assertEqual(total, 66067)

    def test_seeded_random(self):
        rng = random.Random(84517)
        for trial in range(500):
            n = rng.randrange(2, 8)
            density = rng.random()
            rows = [[v for v in range(n) if rng.random() < density] for _ in range(n)]
            self.compare_brute(rows)
            expected = analyze(rows)
            for row in rows:
                rng.shuffle(row)
            self.assertEqual(analyze(rows), expected, msg=f"trial {trial}")

    def test_iterative_long_alternating_cycle(self):
        n = 1500
        rows = [[u, (u + 1) % n] for u in range(n)]
        outcome = analyze(rows)
        self.assertEqual(outcome["status"], "perfect")
        self.assertEqual(outcome["allowed"], [sorted(row) for row in rows])
        self.assertEqual(outcome["forced"], [])

    def test_edge_cannot_appear(self):
        result = analyze([[0, 1], [1]])
        self.assertEqual(result, {"status": "perfect", "matching": [0, 1],
                                  "allowed": [[0], [1]], "forced": [[0, 0], [1, 1]]})

    def test_validation(self):
        for invalid in (None, "", {}, [1], [[True]], [[1.0]], [[None]],
                        [[-1]], [[1]], [[0, 0]]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                analyze(invalid)

    def cli(self, data, *args):
        return subprocess.run([sys.executable, str(MODULE), *args], input=data,
                              text=True, capture_output=True, check=False, timeout=10)

    def test_cli_stdin_and_path(self):
        data = '{"rows":[[0],[0]]}'
        actual = self.cli(data)
        self.assertEqual(actual.returncode, 0, actual.stderr)
        self.assertEqual(json.loads(actual.stdout), analyze([[0], [0]]))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "graph.json")
            path.write_text('{"rows":[]}', encoding="utf-8")
            actual = self.cli('', str(path))
        self.assertEqual(actual.returncode, 0, actual.stderr)
        self.assertEqual(json.loads(actual.stdout), analyze([]))

    def test_cli_bad_input(self):
        for data in ('{', '{"rows":[],"x":[]}', '{"rows":[],"rows":[]}', '{"rows":[[true]]}',
                     '{"rows":[[NaN]]}', '[]', '{}'):
            with self.subTest(data=data):
                actual = self.cli(data)
                self.assertEqual(actual.returncode, 2)
                self.assertEqual(actual.stdout, "")
                self.assertIn("bipartite-hall-audit:", actual.stderr)

    def test_python_39_grammar(self):
        ast.parse(MODULE.read_text(encoding="utf-8"), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
