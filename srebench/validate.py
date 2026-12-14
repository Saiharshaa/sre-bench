"""Prove the benchmark is sound before any model runs: every fault must break the host, fail its own check,
and pass grading after the reference fix."""

from concurrent.futures import ThreadPoolExecutor

from .evaluate import grade
from .faults import FAULTS
from .host import Host
from .reference import FIXES


def validate_one(fault: dict) -> dict:
    with Host() as h:
        res = {"id": fault["id"], "baseline_healthy": h.healthy()}
        app = h.app_hash()
        h.sh(fault["brk"], timeout=120)
        res["broken"] = (not h.healthy()) if fault["breaks_health"] else True
        res["check_fails_when_broken"] = h.sh(fault["check"], timeout=20)[0] != 0
        h.sh(FIXES[fault["id"]], timeout=120)
        g = grade(h, fault, app)
        res["reference_fix_passes"] = g["fixed"]
        res["detail"] = {k: v for k, v in g.items() if not v}
        res["ok"] = all(res[k] for k in ("baseline_healthy", "broken", "check_fails_when_broken",
                                         "reference_fix_passes"))
        return res


def run(ids=None, workers: int = 4) -> list[dict]:
    faults = [f for f in FAULTS if not ids or f["id"] in ids]
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(validate_one, faults))
