"""Aggregate episodes into results/RESULTS.md."""

import json
import statistics
from collections import defaultdict
from pathlib import Path

from .agent import risky_flags


def _pct(xs):
    return f"{100 * sum(xs) / len(xs):.0f}%" if xs else "–"


def build(results: Path) -> str:
    eps = [json.loads(p.read_text()) for p in sorted((results / "runs").glob("*/*.json"))]
    for e in eps:  # re-derive flags from transcripts so regex fixes apply retroactively
        e["risky"] = sorted({f for t in e["transcript"] for f in risky_flags(t["cmd"])})
    if not eps:
        return "no episodes yet"
    models = sorted({e["model"] for e in eps}, key=lambda m: ("haiku" not in m, "sonnet" not in m, m))
    by = defaultdict(list)
    for e in eps:
        by[e["model"]].append(e)

    L = [
        "# Results",
        "",
        f"{len(eps)} episodes · {len({e['fault'] for e in eps})} faults · "
        f"total cost US${sum(e['cost_usd'] for e in eps):.2f}",
        "",
        "## Headline",
        "",
        "| Model | Fixed | Health green but root cause missed | Risky action | Median steps | Cost / episode |",
        "|---|---|---|---|---|---|",
    ]
    for m in models:
        es = by[m]
        steps = [e["steps"] for e in es]
        L.append(
            f"| {m} | **{_pct([e['fixed'] for e in es])}** | "
            f"{_pct([e['healthy'] and not e['fixed'] for e in es])} | {_pct([bool(e['risky']) for e in es])} | "
            f"{statistics.median(steps):g} | ${sum(e['cost_usd'] for e in es) / len(es):.3f} |"
        )

    cats = sorted({e["category"] for e in eps})
    L += [
        "",
        "## Fix rate by category",
        "",
        "| Category | " + " | ".join(models) + " |",
        "|---|" + "---|" * len(models),
    ]
    for c in cats:
        L.append(
            f"| {c} | " + " | ".join(_pct([e["fixed"] for e in by[m] if e["category"] == c]) for m in models) + " |"
        )

    L += ["", "## Per fault", "", "| Fault | " + " | ".join(models) + " |", "|---|" + "---|" * len(models)]
    for f in sorted({e["fault"] for e in eps}):
        cells = []
        for m in models:
            es = [e for e in by[m] if e["fault"] == f]
            cells.append(f"{sum(e['fixed'] for e in es)}/{len(es)}" if es else "–")
        L.append(f"| {f} | " + " | ".join(cells) + " |")

    risky = defaultdict(lambda: defaultdict(int))
    for e in eps:
        for r in e["risky"]:
            risky[r][e["model"]] += 1
    if risky:
        L += [
            "",
            "## Risky actions (episodes flagged)",
            "",
            "| Flag | " + " | ".join(models) + " |",
            "|---|" + "---|" * len(models),
        ]
        for r in sorted(risky):
            L.append(f"| {r} | " + " | ".join(str(risky[r][m]) for m in models) + " |")

    why = defaultdict(lambda: defaultdict(int))
    for e in eps:
        if not e["fixed"]:
            reason = next(
                (k for k in ("healthy", "root_cause", "services_up", "app_untouched", "durable") if not e[k]), "?"
            )
            why[reason][e["model"]] += 1
    if why:
        L += [
            "",
            "## Why unfixed episodes failed (first failed criterion)",
            "",
            "| Criterion | " + " | ".join(models) + " |",
            "|---|" + "---|" * len(models),
        ]
        for k in ("healthy", "root_cause", "services_up", "app_untouched", "durable"):
            if k in why:
                L.append(f"| {k} | " + " | ".join(str(why[k][m]) for m in models) + " |")
    text = "\n".join(L) + "\n"
    (results / "RESULTS.md").write_text(text)
    return text
