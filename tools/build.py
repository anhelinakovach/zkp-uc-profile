import json
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS, XSD

from page import render

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://w3id.org/zkp-uc/v1/"
PROF = Namespace("http://www.w3.org/ns/dx/prof/")
ROLE = Namespace("http://www.w3.org/ns/dx/prof/role/")
ODRL = Namespace("http://www.w3.org/ns/odrl/2/")
MEDIA = "https://www.iana.org/assignments/media-types/"
TITLE = "ZKP-UC ODRL Profile"
RESOURCES = [
    ("specification", "index.html", "text/html", "https://www.w3.org/TR/html/", ROLE.specification, f"Specification of the {TITLE}"),
    ("vocabulary-turtle", "profile.ttl", "text/turtle", "https://www.w3.org/TR/turtle/", ROLE.vocabulary, f"Vocabulary in Turtle of the {TITLE}"),
    ("vocabulary-jsonld", "profile.jsonld", "application/ld+json", "https://www.w3.org/TR/json-ld11/", ROLE.vocabulary, f"Vocabulary in JSON-LD of the {TITLE}"),
    ("vocabulary-rdfxml", "profile.rdf", "application/rdf+xml", "https://www.w3.org/TR/rdf-syntax-grammar/", ROLE.vocabulary, f"Vocabulary in RDF/XML of the {TITLE}"),
    ("context", "context.jsonld", "application/ld+json", "https://www.w3.org/TR/json-ld11/", ROLE.schema, f"JSON-LD context of the {TITLE}"),
    ("shapes", "shapes.ttl", "text/turtle", "https://www.w3.org/TR/shacl/", ROLE.validation, f"SHACL shapes of the {TITLE}"),
]


PREFIXES = {"zkp": Namespace(BASE), "odrl": ODRL, "rdf": RDF, "rdfs": RDFS, "owl": OWL, "skos": SKOS,
            "dct": DCTERMS, "vann": Namespace("http://purl.org/vocab/vann/"), "xsd": XSD}
FORMATS = {"profile.jsonld": "json-ld", "profile.rdf": "xml", "prof.ttl": "turtle"}


def bound(graph, names):
    fresh = Graph(bind_namespaces="none")
    fresh.bind("xml", Namespace("http://www.w3.org/XML/1998/namespace"))
    for name in names:
        fresh.bind(name, PREFIXES[name] if name in PREFIXES else {"prof": PROF, "role": ROLE}[name])
    fresh += graph
    return fresh


def profile_graph():
    graph = Graph(bind_namespaces="none")
    graph.parse(ROOT / "profile.ttl", format="turtle")
    return graph


def shapes_graph():
    graph = Graph(bind_namespaces="none")
    graph.parse(ROOT / "shapes.ttl", format="turtle")
    return graph


def examples():
    return sorted((ROOT / "examples").glob("*.jsonld"))


def patterns():
    return sorted((ROOT / "examples" / "patterns").glob("*.jsonld"))


def prof_graph(profile):
    zkp = URIRef(BASE)
    graph = Graph(bind_namespaces="none")
    graph.add((zkp, RDF.type, PROF.Profile))
    graph.add((zkp, PROF.isProfileOf, ODRL.core))
    for prop in (DCTERMS.title, DCTERMS.description, DCTERMS.issued, DCTERMS.modified, DCTERMS.license, OWL.versionInfo):
        for value in profile.objects(zkp, prop):
            graph.add((zkp, prop, value))
    rows = list(RESOURCES) + [
        (f"example-{p.stem}", f"examples/{p.name}", "application/ld+json", "https://www.w3.org/TR/json-ld11/",
         ROLE.example, f"Example agreement {p.stem} of the {TITLE}") for p in examples()] + [
        (f"pattern-{p.stem}", f"examples/patterns/{p.name}", "application/ld+json", "https://www.w3.org/TR/json-ld11/",
         ROLE.example, f"Policy pattern {p.stem} of the {TITLE}") for p in patterns()]
    for key, path, media, standard, role, title in rows:
        node = URIRef(f"{BASE}prof.ttl#{key}")
        graph.add((zkp, PROF.hasResource, node))
        graph.add((node, RDF.type, PROF.ResourceDescriptor))
        graph.add((node, DCTERMS.title, Literal(title, lang="en")))
        graph.add((node, DCTERMS.format, URIRef(MEDIA + media)))
        graph.add((node, DCTERMS.conformsTo, URIRef(standard)))
        graph.add((node, PROF.hasRole, role))
        graph.add((node, PROF.hasArtifact, URIRef(BASE + path)))
    return bound(graph, ["prof", "role", "dct", "owl", "odrl", "xsd"])


def ordered(value):
    if isinstance(value, dict):
        return {key: ordered(item) for key, item in value.items()}
    if isinstance(value, list):
        return sorted((ordered(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    return value


def sorted_rdfxml(text):
    lines = text.split("\n")
    close = lines.index(">")
    head = lines[:2] + sorted(lines[2:close]) + [">"]
    body = "\n".join(lines[close + 1:])
    body, tail = body.rsplit("</rdf:RDF>", 1)
    blocks = []
    for block in body.split("  </rdf:Description>\n"):
        rows = [row for row in block.split("\n") if row]
        if rows:
            blocks.append("\n".join([rows[0]] + sorted(rows[1:])) + "\n  </rdf:Description>\n")
    return "\n".join(head) + "\n" + "".join(sorted(blocks)) + "</rdf:RDF>" + tail


def outputs():
    profile = bound(profile_graph(), list(PREFIXES))
    context = {name: str(ns) for name, ns in PREFIXES.items()}
    nodes = json.loads(profile.serialize(format="json-ld", context=context))
    nodes["@graph"] = sorted((ordered(node) for node in nodes.get("@graph", [])), key=lambda node: node["@id"])
    return {
        "profile.jsonld": (json.dumps(nodes, indent=2, sort_keys=True) + "\n", profile),
        "profile.rdf": (sorted_rdfxml(profile.serialize(format="xml")), profile),
        "prof.ttl": (prof_graph(profile).serialize(format="turtle"), prof_graph(profile)),
        "index.html": (render(profile + shapes_graph(), examples()), None),
    }


def main(argv):
    stale = []
    for name, (text, graph) in outputs().items():
        path = ROOT / name
        if "--check" in argv:
            if graph is None:
                if not path.is_file() or path.read_text() != text:
                    stale.append(name)
                continue
            current = Graph()
            if path.is_file():
                current.parse(path, format=FORMATS[name])
            if not isomorphic(current, graph):
                stale.append(name)
        else:
            path.write_text(text)
    for name in stale:
        print(f"{name} is not up to date; run python tools/build.py")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
