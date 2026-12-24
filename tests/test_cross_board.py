"""The cross-board audit: vendor matching, source tags, and nothing in it that writes to the database."""
import json
import re
from pathlib import Path

import pytest

import report_cross_board as cb

OUT = Path(cb.__file__).parent / "reports/cross_board_audit"
TAG = re.compile(r"\[(DB|WEB-OFFICIAL|OUTSIDE|LEAD-UNVERIFIED)\]")


def test_vendor_key_ignores_company_endings_only():
    assert cb.vendor_key("Nisivoccia, LLP") == cb.vendor_key("NISIVOCCIA LLP")
    assert cb.vendor_key("Artistic Fence Co., Inc.") != cb.vendor_key("Artistic Tile Co., Inc.")


@pytest.mark.parametrize("name,hit,miss", [
    ("Fire & Safety Services, Ltd.", "Purchase from Fire & Safety Services", "Emergency services contract"),
    ("Montana Construction Corp., Inc.", "Montana Construction Corp.", "Keystone construction award"),
    ("777 Nutley, LLC", "sale from 777 Nutley, LLC", "Township of Nutley"),
])
def test_a_vendor_is_matched_by_its_own_words(name, hit, miss):
    assert cb.vendor_pattern(name).search(hit)
    assert not cb.vendor_pattern(name).search(miss)


def test_every_firm_has_a_list_of_full_names():
    for firm, _role, likes in cb.PROFESSIONALS:
        assert isinstance(likes, tuple) and all(len(x) > 3 for x in likes), firm


def test_every_finding_carries_a_source_tag():
    lines = (OUT / "02_red_flag_ledger.md").read_text().splitlines()
    bullets = [x for x in lines if x.startswith("- ")]
    assert len(bullets) > 40
    assert [x for x in bullets if not TAG.search(x)] == []


def test_every_lead_says_it_is_unverified():
    leads = (OUT / "02_red_flag_ledger.md").read_text().split("## LEAD_REQUIRING_VERIFICATION")[1].split("\n## ")[0]
    for block in leads.split("\n### ")[1:]:
        assert "[LEAD-UNVERIFIED]" in block, block[:60]


def test_the_database_is_opened_read_only():
    source = Path(cb.__file__).read_text()
    assert "mode=ro" in source
    assert not re.search(r"execute\w*\(\s*f?[\"']+\s*(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER)", source, re.I)


def test_baseline_totals_belong_to_their_own_firm():
    d = json.loads((OUT / "baseline_entities.json").read_text())
    paid = {f["firm"]: f["paid"] for f in d["professional_firms"]}
    assert len(d["top_vendors"]) == 50
    assert paid["Piro Zinna"] < 1_000_000          # not the 777 Bloomfield Avenue seller's total
