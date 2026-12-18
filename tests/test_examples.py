import json

import pytest

import zkp_odrl as z

EXAMPLES = sorted((z.ROOT / "examples").glob("*.jsonld")) + sorted((z.ROOT / "examples" / "patterns").glob("*.jsonld"))
NEGATIVE = json.loads((z.ROOT / "examples" / "negative" / "manifest.json").read_text())


def test_every_negative_example_is_listed():
    listed = {case["file"] for case in NEGATIVE}
    present = {p.name for p in (z.ROOT / "examples" / "negative").glob("*.jsonld")}
    assert listed == present


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_conforms_to_the_profile_and_to_odrl(path):
    assert z.check(path) == []


@pytest.mark.parametrize("case", NEGATIVE, ids=lambda c: c["file"])
def test_negative_example_is_rejected_for_its_reason(case):
    findings = z.check(z.ROOT / "examples" / "negative" / case["file"])
    assert any(case["message"] in finding for finding in findings), findings


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_example_declares_the_profile(path):
    assert z.PROFILE_IRI in json.loads(path.read_text())["profile"]


def test_every_pattern_of_the_page_has_its_agreement():
    import page
    stems = {stem for stem, *_ in page.PATTERNS}
    files = {p.stem for p in (z.ROOT / "examples" / "patterns").glob("*.jsonld")}
    assert stems == files


@pytest.mark.parametrize("path", sorted((z.ROOT / "examples" / "patterns").glob("*.jsonld")), ids=lambda p: p.stem)
def test_refined_actions_use_rdf_value_and_units_are_iris(path):
    text = path.read_text()
    document = json.loads(text)

    def walk(node):
        if isinstance(node, dict):
            action = node.get("action")
            if isinstance(action, dict):
                assert "refinement" not in action, path.name
            if "unit" in node:
                assert isinstance(node["unit"], dict) and "@id" in node["unit"], path.name
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(document)
