import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from src.dlt_back_shadow import observe, predict
from src.dlt_structure import atomic_json


class Shadow(unittest.TestCase):
    def test_excludes_current_window(self):
        row = ([1,2,3,4,5], [3,4])
        rows = [row]*41 + [(row[0], [7,8])]*10
        self.assertEqual(predict(rows), {"front":[(3,4)], "joint":[(3,4)]})

    def test_settle_before_cutoff_only(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            history = [dict(issue=str(i), date="2026-12-30", front=[1,2,3,4,5],
                            back=[1,2]) for i in range(1,53)]
            saved = dict(version=1, cutoff="51", pairs={"front":[[1,2],[2,3]]})
            for hour, expected in [(11,1.5),(12,None)]:
                saved["created_at"] = f"2026-12-30T{hour}:00:00+00:00"
                (folder/"52.json").write_text(json.dumps(dict(target="52",back_shadow=saved)))
                scores = observe(history,53,folder)["settled"]
                self.assertEqual(scores.get("front",{}).get("hits"),expected)

    def test_observation_survives_report_writeback(self):
        history = [dict(issue=str(i), date="2026-12-30", front=[1, 2, 3, 4, 5],
                        back=[3, 4]) for i in range(1, 53)]
        with TemporaryDirectory() as d:
            folder = Path(d)
            report = {"back_shadow": observe(history, 53, folder)}
            path = folder / "53.json"
            atomic_json(report, path)
            self.assertEqual(json.loads(path.read_text()), report)
            self.assertEqual(report["back_shadow"]["pairs"]["front"], [[3, 4]])
