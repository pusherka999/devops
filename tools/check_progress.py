"""Compare two local course exports without printing notes or paths."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from course_core import load_state


def compare(before, after):
    old, new = load_state(before), load_state(after)
    changes = {}
    for key in ("done", "flags", "labs", "passed"):
        changes["lost_" + key] = len(set(old[key]) - set(new[key]))
    changes["lost_notes"] = len(old["notes"].keys() - new["notes"].keys())
    changes["edited_notes"] = sum(
        old["notes"][k] != new["notes"][k]
        for k in old["notes"].keys() & new["notes"].keys()
    )
    changes["score_drop"] = max(0, old["best"] - new["best"])
    changes["reset_stages"] = sum(
        new["stages"].get(k, -1) < value
        for k, value in old["stages"].items()
    )
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        if not all(p.is_file() for p in (args.before, args.after)):
            raise ValueError
        result = compare(args.before, args.after)
    except (ValueError, OSError, RecursionError):
        parser.error("Expected two valid course exports")
    print(json.dumps(result, sort_keys=True))
    return int(any(result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
