"""Read original test inputs from Git without changing the checkout."""
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
# Last revision before the historical publication cleanup.
PUBLICATION_REV = "f0ff3e08761b3f31ee695a88f5cba2e1f6cd40cf"


def published_issue(issue):
    path = "public/data/published_recommendations.json"
    original = subprocess.check_output(["git", "show", f"{PUBLICATION_REV}:{path}"], cwd=ROOT)
    record, = [s for s in json.loads(original)["items"] if s["issue"] == issue]
    # If the live store includes the issue, it must still match the original.
    for current in json.loads((ROOT / path).read_bytes())["items"]:
        if current["issue"] == issue and current != record:
            raise AssertionError(f"Published issue {issue} differs from its frozen record")
    return record


def production_changes(revision):
    """Compare the research release to the pre-P3-3 tree, including data and UI."""
    baseline = "4327e1ba000992de4078146748550c659cbf3e3c^"
    return subprocess.check_output(
        ["git", "diff", "--name-only", baseline, revision, "--",
         "src", "config", "public", "data", ":!src/evaluation"],
        cwd=ROOT, text=True,
    ).splitlines()
