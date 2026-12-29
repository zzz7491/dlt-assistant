"""Offline D scoring audit. Run python -m scripts.check_dlt_gap from the repo root."""
import json
from pathlib import Path

from src.analyzer import (analyze_missing_cycle, analyze_number_temperature,
                          analyze_previous_overlap)
from src.recommender import _strategy_scored


def audit(history, cfg):
    rows = sorted(history, key=lambda row: int(row["issue"]))
    if len(rows) < 301 or len({int(row["issue"]) for row in rows}) != len(rows):
        raise ValueError("need unique draws and 300 warmup periods")
    output = []
    for t in range(300, len(rows)):
        past = rows[:t]
        pick = _strategy_scored({}, cfg, None, {
            "temperature": analyze_number_temperature(past),
            "missing_cycle": analyze_missing_cycle(past),
            "overlap": analyze_previous_overlap(past),
            "prev_issue": past[-1],
        })
        draw = rows[t]
        result = {"issue": draw["issue"], "version": pick["model_version"]}
        for zone in ("front", "back"):
            previous = set(past[-1][zone])
            result[zone + "_hits"] = len(set(pick[zone]).intersection(draw[zone]))
            for label, item in (("d", pick), ("actual", draw)):
                balls = set(item[zone])
                result[label + "_" + zone + "_repeat"] = bool(previous & balls)
                result[label + "_" + zone + "_adjacent"] = any(n + 1 in balls for n in balls)
        output.append(result)
    return output


if __name__ == "__main__":
    import yaml

    cfg = yaml.safe_load(Path("config/settings.yaml").read_text(encoding="utf-8"))
    data = json.loads(Path("public/data/dlt_history.json").read_text(encoding="utf-8"))
    rows = audit(sorted(data["issues"], key=lambda r: int(r["issue"]))[-1000:], cfg)
    print(rows[0]["issue"], rows[-1]["issue"], rows[-1]["version"], len(rows))
    for key in list(rows[0])[2:]:
        print(key, sum(row[key] for row in rows))
