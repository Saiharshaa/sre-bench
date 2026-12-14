from srebench.faults import FAULTS
from srebench.reference import FIXES


def test_every_fault_has_a_reference_fix_and_fields():
    for f in FAULTS:
        assert f["id"] in FIXES
        assert {"symptom", "brk", "check", "category", "difficulty"} <= set(f)
        assert "orders-api" in f["symptom"] or f["category"] in ("config", "permissions", "network", "compound")


def test_ids_unique():
    assert len({f["id"] for f in FAULTS}) == len(FAULTS)
