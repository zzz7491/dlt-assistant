import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.ai_cycle import request_reflection
from src import dlt_structure as ds
from src.common import ai_pick
from src.publisher import snapshot_hash

PICK = dict(front=[3, 11, 19, 25, 33], back=[7, 12])
DRAW = dict(front=[4, 10, 23, 28, 33], back=[4, 9])
RUN = dict(front=[11, 10, 8, 9, 25], back=[4, 5])


def sample(n=25):
    draws, recs = [], []
    for i in range(n):
        day = date(2026, 1, 2) + timedelta(days=i)
        draws.append(dict(issue=str(26001+i), date=day.isoformat(), **{
            k+str(j): v for k in RUN for j, v in enumerate(RUN[k], 1)}))
        for key, pair in (("A", RUN), ("F", PICK)):
            recs.append(dict(target_issue=str(26001+i), idx=0, strategy=key,
                             date=(day-timedelta(days=1)).isoformat(), **pair))
    return draws, recs


class TestStructure(unittest.TestCase):
    def test_runs(self):
        f = ds.features(ds.ticket(RUN))
        self.assertTrue(f["run4"] and f["back_run"])
        self.assertFalse(f["run5"] or f["two_groups"])
        pair = ds.ticket(dict(RUN, front=[5, 6, 17, 18, 27]))
        self.assertTrue(ds.features(pair)["two_groups"])
        self.assertFalse(ds.features(pair)["run3"])
        self.assertTrue(ai_pick._validate("dlt", RUN))
        with self.assertRaises(ValueError):
            ds.ticket(dict(RUN, back=[1, 1]))

    def test_math(self):
        r = request_reflection(dict(issue="26148", identity=dict(single=PICK, actual=DRAW)))
        self.assertEqual((r["front_hits"], r["back_hits"]), (1, 0))
        self.assertEqual(r["front_distances"], {"4": 1, "10": 1, "23": 2, "28": 3, "33": 0})
        self.assertIsNone(r["verdict"])

    def test_gate(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"snapshot"
            h = [dict(DRAW, issue="26148")]
            snap = dict(issue="26148", numbers=PICK, primary_strategy="F-AI")
            snap["snapshot_hash"] = snapshot_hash(snap)
            path.write_text(json.dumps(dict(items=[snap])))
            with ds.reviewed(h, "26149", Path(tmp), path) as r:
                self.assertEqual(ds.ACTIVE_REVIEW.get(), r)
                self.assertTrue((Path(tmp)/"26149.json").exists())
                self.assertEqual(r["distances"]["23"], 2)
            self.assertIsNone(ds.ACTIVE_REVIEW.get())
            with self.assertRaises(ValueError):
                ds.preflight(h, "26148", path)
            for rows in ([], [dict(snap, numbers=RUN)], [snap, snap]):
                path.write_text(json.dumps(dict(items=rows)))
                with self.assertRaises(ValueError):
                    ds.preflight(h, "26149", path)

    def test_resume_after_missed_27001_publication(self):
        history = [
            dict(issue="26150", date="2026-12-30", front=[2, 5, 23, 32, 35], back=[8, 9]),
            dict(issue="27001", date="2027-01-02", front=[5, 15, 16, 33, 34], back=[8, 10]),
        ]
        snap = dict(issue="26150", numbers=PICK, primary_strategy="F-AI")
        snap["snapshot_hash"] = snapshot_hash(snap)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "snapshots.json"
            path.write_text(json.dumps(dict(items=[snap])))
            with ds.reviewed(history, "27002", folder, path) as review:
                self.assertIsNone(review["snapshot_hash"])
                self.assertIsNone(review["front_hits"])
                self.assertIsNone(review["back_hits"])
                self.assertIn("漏发", review["text"])
            self.assertEqual(json.loads(path.read_text())["items"], [snap])
            self.assertFalse((folder / "27001.json").exists())

            history.append(dict(DRAW, issue="27002", date="2027-01-04"))
            with self.assertRaisesRegex(ValueError, "missing DLT snapshot 27002"):
                ds.preflight(history, "27003", path)

    def test_prompt(self):
        for game in ("dlt", "ssq"):
            sink = []
            with patch.object(ai_pick, "_call", return_value=dict(RUN)):
                ai_pick.synthesize(game, "26149", [dict(RUN, strategy=k) for k in "AB"],
                                   guidance="test", prompt_sink=sink)
            self.assertEqual(ds.POLICY in sink[0], game == "dlt")
            self.assertEqual("保持结构均衡" in sink[0], game != "dlt")

    def test_learning(self):
        d, r = sample(102)
        a = ds.experiment(d, r)
        self.assertEqual(a["rounds"][0]["chosen"], "F")
        self.assertEqual(a["rounds"][1]["chosen"], "A")
        self.assertEqual(a["rounds"][99]["shadow_leader"], "F")
        self.assertEqual(a["rounds"][100]["shadow_leader"], "challenger")
        self.assertEqual(ds.shadow_leader(a["rounds"] + [
            dict(challenger=[0, 0], F=[5, 2], random=[0, 0])]*50), "F")
        self.assertEqual(a["rounds"][:25], ds.experiment(d[:25], r)["rounds"])
        d[-1]["front5"] = 35
        b = ds.experiment(d, r)
        for key in ("weights", "chosen", "shadow_leader"):
            self.assertEqual(a["rounds"][-1][key], b["rounds"][-1][key])
        r[-1]["date"] = d[-1]["date"]
        self.assertEqual(len(ds.experiment(d, r)["rounds"]), 101)

    def test_repair(self):
        d, r = sample()
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"report"
            p.write_text("bad")
            result = ds.refresh(d, r, p)
            self.assertTrue(any(x["strategy"] == "F" for x in result["alerts"]))
            saved = p.read_bytes()
            ds.refresh(d, r, p)
            self.assertEqual(saved, p.read_bytes())
            with self.assertRaises(ValueError):
                ds.refresh(d[:-1], r, p)
            self.assertEqual(saved, p.read_bytes())

    def test_review_reaches_ai_before_output(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"snapshot"
            snap = dict(issue="26148", numbers=PICK, primary_strategy="F-AI")
            snap["snapshot_hash"] = snapshot_hash(snap)
            path.write_text(json.dumps(dict(items=[snap])))
            response = {"choices": [{"message": {"content": json.dumps(RUN)}}]}
            with ds.reviewed([dict(DRAW, issue="26148")], "26149", Path(tmp), path) as review, \
                    patch.object(ai_pick, "_env_chain", return_value=("offline", "https://test.invalid", ["test"])), \
                    patch.object(ai_pick, "_post_json", return_value=response) as post:
                for k in ("C", "E", "F"):
                    result = ai_pick._call("dlt", "26149", "test", k)
                    self.assertEqual(result["front"], sorted(RUN["front"]))
                    prompt = post.call_args.kwargs["payload"]["messages"][-1]["content"]
                    self.assertIn(review["text"], prompt)
                    self.assertIn(ds.POLICY, prompt)

    def test_concentrated_shapes_survive(self):
        from src import recommender as rec
        from collections import Counter
        for front in ([1, 2, 3, 4, 5], [31, 32, 33, 34, 35], [1, 3, 5, 7, 9],
                      [22, 24, 26, 28, 30], [5, 6, 7, 8, 22], [5, 6, 17, 18, 27]):
            shape = dict(front=front, back=[11, 12])
            data = {}
            for zone, limit in (("front", 35), ("back", 12)):
                for name in ("freq", "recent_freq", "cur_omit"):
                    data[zone+"_"+name] = {n: int(n in shape[zone]) for n in range(1, limit+1)}
            self.assertEqual(rec._strategy_balanced(data, {}, None), shape)
            self.assertEqual(rec._strategy_hotcold(data, {}, None), shape)
            self.assertEqual(ai_pick._validate("dlt", shape), shape)
            def score(n, *args, **kwargs):
                return {"number": n, "score_total": 90 if n in front else 10,
                        "factors": Counter()}
            with patch("src.scorer.calculate_number_score", side_effect=score):
                self.assertEqual(rec._strategy_scored(data, {}, None, {})["front"], front)

    def test_only_matched_candidates_explain_f(self):
        from src.publisher import _build_primary_explanation
        primary = dict(PICK, strategy="F-AI", target_issue="26149")
        peers = [dict(PICK, strategy="D-x", target_issue="26149"),
                 dict(PICK, strategy="A-x", target_issue="26148")]
        expl = _build_primary_explanation(primary, {"issues": [DRAW]}, candidates=peers)
        self.assertEqual(expl["reason_status"], "ok")
        self.assertIn("03（D）", expl["factors"][0]["detail"])
        self.assertNotIn("A", expl["factors"][0]["detail"])

    def test_dynamic_votes_by_zone(self):
        from src.dlt_weights import scorecard, blend
        rows = [dict(PICK, strategy="A-x", target_issue="26148", idx=0),
                dict(DRAW, strategy="D-x", target_issue="26148", idx=0)]
        with TemporaryDirectory() as folder:
            path = Path(folder)
            prior = {"strategies": [{"strategy": "D-x", "recent": [
                {"issue": "26148", "hits": 0, "hits_sub": 0},
                {"issue": "26149", "hits": 5, "hits_sub": 2}]}]}
            (path/"strategy_reviews.json").write_text(json.dumps(prior))
            (path/"recommendations.json").write_text(json.dumps(rows))
            actual = ds.ticket(dict(DRAW, back=PICK["back"]))
            scores = scorecard({26148: actual}, path)
            self.assertEqual(scores["D"]["n"], 1)
            self.assertEqual(scores["D"]["latest_hits"], [5, 0])
            self.assertEqual(scores["A"]["accuracy"], [0.2, 1])
            self.assertEqual(scores["C"]["n"], 0)
            # Disjoint AI proposal isolates the effect of the dynamic weights.
            neutral = {"front": [15, 16, 17, 18, 20], "back": [1, 2]}
            result, evidence = blend(rows, neutral, scores)
            self.assertGreater(evidence["front"]["weights"]["D"], .5)
            self.assertGreater(evidence["back"]["weights"]["A"], .5)
            self.assertNotIn("F", evidence["front"]["weights"])
            self.assertEqual(result["front"], DRAW["front"])
            self.assertEqual(result["back"], PICK["back"])
            self.assertEqual(result, blend(rows[::-1], neutral, scores)[0])
