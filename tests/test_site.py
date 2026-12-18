import re

import build
import zkp_odrl as z


def test_generated_files_are_up_to_date():
    assert build.main(["--check"]) == 0


def test_page_has_a_section_for_every_term_and_example():
    page = (z.ROOT / "index.html").read_text()
    for name in ("verifyProof", "proofInterval", "provedRule"):
        assert f'id="{name}"' in page
    for path in (z.ROOT / "examples").glob("*.jsonld"):
        assert f'href="examples/{path.name}"' in page
    for path in (z.ROOT / "examples" / "patterns").glob("*.jsonld"):
        assert f'href="examples/patterns/{path.name}"' in page


def test_page_links_resolve_to_files_or_anchors():
    page = (z.ROOT / "index.html").read_text()
    anchors = set(re.findall(r'id="([^"]+)"', page))
    for target in re.findall(r'href="([^"]+)"', page):
        if target.startswith("#"):
            assert target[1:] in anchors, target
        elif not target.startswith("http"):
            assert (z.ROOT / target).is_file(), target
