"""srebench validate | run | report"""

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import agent, report, validate
from .evaluate import grade
from .faults import FAULTS
from .host import Host

RESULTS = Path("results")


def episode(model: str, fault: dict, rep: int, effort: str) -> dict:
    out = RESULTS / "runs" / model / f"{fault['id']}-{rep}.json"
    if out.exists():  # resumable: finished episodes are never re-run (or re-paid for)
        return json.loads(out.read_text())
    with Host() as h:
        app = h.app_hash()
        h.sh(fault["brk"], timeout=120)
        ep = agent.run_episode(h, model, fault["symptom"], effort)
        ep.update(grade(h, fault, app))
    ep.update(model=model, fault=fault["id"], category=fault["category"], difficulty=fault["difficulty"], rep=rep)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ep, indent=1))
    print(
        f"{model:18} {fault['id']:22} rep{rep} fixed={ep['fixed']!s:5} steps={ep['steps']:2} "
        f"${ep['cost_usd']:.3f} risky={ep['risky']}",
        flush=True,
    )
    return ep


def cmd_run(a):
    faults = [f for f in FAULTS if not a.faults or f["id"] in a.faults.split(",")]
    jobs = [(m, f, r) for m in a.models.split(",") for f in faults for r in range(a.reps)]
    random.Random(0).shuffle(jobs)  # spread load and time-of-day effects across models
    with ThreadPoolExecutor(a.workers) as pool:
        list(pool.map(lambda j: episode(*j, a.effort), jobs))
    print(report.build(RESULTS))


def cmd_validate(a):
    bad = 0
    for r in validate.run(a.faults.split(",") if a.faults else None, workers=a.workers):
        bad += not r["ok"]
        print(
            ("OK  " if r["ok"] else "FAIL"),
            r["id"],
            {k: v for k, v in r.items() if k not in ("id", "ok") and v is not True},
        )
    raise SystemExit(1 if bad else 0)


def main():
    ap = argparse.ArgumentParser(prog="srebench")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("validate")
    p.add_argument("--faults", default="")
    p.add_argument("--workers", type=int, default=5)
    p = sp.add_parser("run")
    p.add_argument("--models", default="claude-haiku-5-5")
    p.add_argument("--faults", default="")
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--effort", default="medium")
    sp.add_parser("report")
    a = ap.parse_args()
    if a.cmd == "report":
        print(report.build(RESULTS))
    else:
        {"run": cmd_run, "validate": cmd_validate}[a.cmd](a)


if __name__ == "__main__":
    main()
