import json

from srebench import report


def test_median_of_an_even_number_of_episodes(tmp_path):
    base = dict(
        model="claude-haiku-5-5", fault="disk_full", category="disk", cost_usd=0.01, transcript=[], risky=[],
        healthy=True, root_cause=True, services_up=True, app_untouched=True, durable=True, fixed=True,
    )  # fmt: skip
    (tmp_path / "runs" / "claude-haiku-5-5").mkdir(parents=True)
    for rep, steps in enumerate([2, 4, 6, 20]):
        out = tmp_path / "runs" / "claude-haiku-5-5" / f"disk_full-{rep}.json"
        out.write_text(json.dumps({**base, "steps": steps}))
    row = next(line for line in report.build(tmp_path).splitlines() if line.startswith("| claude-haiku-5-5 | **"))
    assert row.split(" | ")[4] == "5"  # the middle of 4 and 6, not the upper one
