import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".claude/skills/interval-overlap-join-audit/scripts/audit.py"


def record(i, a, b):
    return {"id": i, "start": a, "end": b}


def claim(l, r, a, b):
    return {"left_id": l, "right_id": r, "start": a, "end": b}


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "input.json"
        self.base = {"left": [record("a", 0, 2)], "right": [record("b", 1, 3)], "claims": [claim("a", "b", 1, 2)]}

    def tearDown(self):
        self.tmp.cleanup()

    def CLI(self, path, code):
        proc = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, timeout=5)
        self.assertEqual(proc.returncode, code, (proc.stdout, proc.stderr))
        self.assertEqual(proc.stderr, "")
        return json.loads(proc.stdout)

    def run_data(self, data, code):
        self.file.write_text(json.dumps(data))
        before = self.file.read_bytes()
        response = self.CLI(self.file, code)
        self.assertEqual(before, self.file.read_bytes())
        return response

    def raw(self, raw, code=3):
        self.file.write_bytes(raw)
        return self.CLI(self.file, code)

    def test_examples(self):
        for name, code in [("pass", 0), ("review", 2), ("fail", 1)]:
            with self.subTest(name=name):
                self.CLI(ROOT / "examples" / (name+".json"), code)

    def test_empty(self):
        self.run_data({"left": [], "right": [], "claims": []}, 0)

    def test_same_name_different_sides(self):
        self.base["right"][0]["id"] = "a"
        self.base["claims"][0]["right_id"] = "a"
        self.run_data(self.base, 0)

    def test_duplicate_pair(self):
        self.base["claims"] *= 2
        r = self.run_data(self.base, 1)
        self.assertEqual(r["contradictions"][0]["reason"], "duplicate_claim")

    def test_wrong_span(self):
        self.base["claims"][0]["end"] = 3
        r = self.run_data(self.base, 1)
        self.assertEqual(r["contradictions"][0]["reason"], "wrong_span")

    def test_unknown_id(self):
        self.base["claims"][0]["right_id"] = "xyz"
        r = self.run_data(self.base, 1)
        self.assertEqual(r["contradictions"][0]["reason"], "unknown_id")
        self.assertEqual(len(r["missing"]), 1)

    def test_touching(self):
        self.base["right"][0]["start"] = 2
        r = self.run_data(self.base, 1)
        self.assertEqual(r["contradictions"][0]["reason"], "nonoverlap_claim")
        self.base["claims"] = []
        self.run_data(self.base, 0)

    def test_disjoint(self):
        self.base["right"][0]["start"] = 3
        self.base["right"][0]["end"] = 4
        self.run_data(self.base, 1)

    def test_missing(self):
        self.base["claims"] = []
        r = self.run_data(self.base, 2)
        self.assertEqual(r["missing"], [{"pair":["a","b"],"start":"1","end":"2"}])

    def test_exact_decimal(self):
        self.base["left"] = [record("a", "-0.123456789", "999999999999999999.999999999")]
        self.base["right"] = [record("b", "-0.000000001", "999999999999999999.999999998")]
        self.base["claims"] = [claim("a", "b", "-0.000000001", "999999999999999999.999999998")]
        self.run_data(self.base, 0)

    def test_strict_coordinates(self):
        for v in (True, None, 0.5, "01", "+1", "1e2", "0.1234567891", "1234567890123456789",
                  1234567890123456789, "NaN", "", [], {}, " 1", "2026-12-28"):
            with self.subTest(v=v):
                self.base["left"][0]["start"] = v
                self.run_data(self.base, 3)

    def test_invalid_spans(self):
        for start,end in ((2,2),(3,2),("-0",0)):
            with self.subTest(start=start,end=end):
                self.base["left"][0].update({"start":start, "end":end})
                self.run_data(self.base, 3)

    def test_duplicate_id(self):
        self.base["left"] *= 2
        self.run_data(self.base, 3)

    def test_extra_key(self):
        self.base["claims"][0]["meta"] = "no"
        self.run_data(self.base, 3)

    def test_missing_key(self):
        del self.base["claims"][0]["end"]
        self.run_data(self.base, 3)

    def test_invalid_ids(self):
        for v in ("", "not valid", "é", 7, None, "x"*81):
            with self.subTest(v=v):
                self.base["left"][0]["id"] = v
                self.run_data(self.base, 3)

    def test_duplicate_keys(self):
        self.raw(b'{"left":[],"left":[],"right":[],"claims":[]}')

    def test_invalid_json(self):
        for raw in (b'{"left":[NaN]}', b'{"x":Infinity}', b'{"x":-Infinity}', b'[]', b'{', b'{} trailing', b'\xff', b'['*2000 + b']'*2000):
            with self.subTest(raw=raw[:20]):
                self.raw(raw)

    def test_size(self):
        self.raw(b' ' * 2_000_001)

    def test_row_bound(self):
        self.base["left"] = [record(str(i),0,1) for i in range(501)]
        self.run_data(self.base, 3)

    def test_overlap_bound(self):
        self.base["left"] = [record("l"+str(i),0,2) for i in range(142)]
        self.base["right"] = [record("r"+str(i),0,2) for i in range(142)]
        self.run_data(self.base, 3)

    def test_directory(self):
        self.CLI(self.tmp.name, 3)

    def test_symlink(self):
        self.file.write_text(json.dumps(self.base))
        link = Path(self.tmp.name)/"link"
        link.symlink_to(self.file)
        self.CLI(link, 3)

    def test_fifo(self):
        fifo = Path(self.tmp.name)/"fifo"
        os.mkfifo(fifo)
        self.CLI(fifo, 3)

    def test_missing_file(self):
        self.CLI(self.file, 3)

    def test_seeded_oracle(self):
        # Independent finite discrete-cell oracle: each integer sample represents
        # [k/100,k+1/100). A join is intersection of cell sets, not max/min code.
        rng = random.Random(48195)
        def to_decimal(k):
            return ("-" if k<0 else "") + str(abs(k)//100) + "." + str(abs(k)%100).zfill(2)
        pair_checks = 0
        for i in range(42):
            grids = []
            data = {"left": [], "right": [], "claims": []}
            for side in ("left","right"):
                g = {}
                for j in range(rng.randint(1,8)):
                    a,b = sorted(rng.sample(range(-50,51),2))
                    name = side+str(j)
                    data[side].append(record(name,to_decimal(a),to_decimal(b)))
                    g[name] = set(range(a,b))
                grids.append(g)
            expected = {}
            for l, cells_l in grids[0].items():
                for r, cells_r in grids[1].items():
                    pair_checks += 1
                    cells = cells_l & cells_r
                    if cells:
                        p = (l,r)
                        expected[p] = (min(cells),max(cells)+1)
                        data["claims"].append(claim(l,r,to_decimal(expected[p][0]),to_decimal(expected[p][1])))
            rng.shuffle(data["claims"])
            verdict = self.run_data(data,0)
            self.assertEqual(verdict["expected_count"],len(expected))
            if expected:
                removed = data["claims"].pop()
                result = self.run_data(data,2)
                self.assertEqual([removed["left_id"],removed["right_id"]], result["missing"][0]["pair"])
                data["claims"].append(dict(removed, end=to_decimal(expected[(removed["left_id"],removed["right_id"])][1]+1)))
                result = self.run_data(data,1)
                self.assertTrue(any(x["reason"]=="wrong_span" for x in result["contradictions"]))
        self.assertGreater(pair_checks,700)


if __name__ == "__main__":
    unittest.main()
