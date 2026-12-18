import re

import zkp_odrl as z

RULES = (z.ROOT / "w3id" / "ids" / "zkp-uc" / ".htaccess").read_text()
SITE = "https://anhelinakovach.github.io/zkp-uc-profile/"


def resolve(path, accept=""):
    pending = None
    for line in RULES.splitlines():
        line = line.strip()
        if line.startswith("RewriteCond"):
            pattern = line.split()[2]
            pending = re.search(pattern, accept) is not None
            continue
        if line.startswith("RewriteRule"):
            _, pattern, target, _ = line.split()
            match = re.match(pattern, path)
            if match and pending in (None, True):
                return match.expand(target.replace("$", "\\"))
            pending = None
    return None


def test_namespace_negotiates_the_page_the_vocabulary_and_the_context():
    assert resolve("v1/") == SITE + "index.html"
    assert resolve("v1/", "text/turtle") == SITE + "profile.ttl"
    assert resolve("v1/", "application/ld+json") == SITE + "context.jsonld"
    assert resolve("v1/", "application/rdf+xml") == SITE + "profile.rdf"


def test_every_term_resolves_to_its_section_or_to_the_vocabulary():
    for name in ("verifyProof", "proofInterval", "provedRule"):
        assert resolve(f"v1/{name}") == SITE + f"index.html#{name}"
        assert resolve(f"v1/{name}", "text/turtle") == SITE + "profile.ttl"


def test_every_published_file_resolves():
    for name in ("index.html", "profile.ttl", "profile.jsonld", "profile.rdf", "context.jsonld", "shapes.ttl", "prof.ttl"):
        assert resolve(f"v1/{name}") == SITE + name
        assert (z.ROOT / name).is_file()
    for path in (z.ROOT / "examples").glob("*.jsonld"):
        assert resolve(f"v1/examples/{path.name}") == SITE + f"examples/{path.name}"


def test_every_pattern_resolves():
    for path in (z.ROOT / "examples" / "patterns").glob("*.jsonld"):
        assert resolve(f"v1/examples/patterns/{path.name}") == SITE + f"examples/patterns/{path.name}"
