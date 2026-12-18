import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen

import pyshacl
from pyld import jsonld
from rdflib import Graph, Namespace
from rdflib.namespace import RDF, RDFS, SH

ROOT = Path(__file__).resolve().parent.parent
ZKP = Namespace("https://w3id.org/zkp-uc/v1/")
ODRL = Namespace("http://www.w3.org/ns/odrl/2/")
PROFILE_IRI = str(ZKP)
CACHE = ROOT / ".cache" / "odrl"
POE = "https://raw.githubusercontent.com/w3c/poe/944ab42f8f1440cecaa4f57ebc13018312b00c6b/"
ODRL_FILES = {
    "ODRL22.ttl": (POE + "vocab/ODRL22.ttl", "c22a8b8548f18a5c2c1d6e8d79d7801aa073b96b5559c23f0e692074b26a26a5"),
    "odrl-shapes.ttl": (POE + "semantics/shacl/shapesv2.ttl", "6c521e80750370cae155ac915d2465a9fa4a21cc61cfc5e43f77205d6bd1c0b8"),
}
RULE_LINKS = (ODRL.permission, ODRL.prohibition, ODRL.obligation)
FUNCTIONS = (ODRL.assigner, ODRL.assignee)
SHARED = (ODRL.action, ODRL.target) + FUNCTIONS
LOCAL_CONTEXTS = {
    "http://www.w3.org/ns/odrl.jsonld": ROOT / "tools" / "contexts" / "odrl.jsonld",
    PROFILE_IRI: ROOT / "context.jsonld",
    PROFILE_IRI + "context.jsonld": ROOT / "context.jsonld",
}


def document_loader(url, options=None):
    path = LOCAL_CONTEXTS.get(url)
    if path is None:
        raise jsonld.JsonLdError("context not available offline", "loading document failed", {"url": url})
    return {"contentType": "application/ld+json", "contextUrl": None, "documentUrl": url,
            "document": json.loads(path.read_text())}


def turtle(path):
    graph = Graph()
    graph.parse(path, format="turtle")
    return graph


def load_profile():
    return turtle(ROOT / "profile.ttl")


def load_shapes():
    return turtle(ROOT / "shapes.ttl")


def load_policy(path):
    document = json.loads(Path(path).read_text())
    nquads = jsonld.to_rdf(document, {"format": "application/n-quads", "documentLoader": document_loader})
    graph = Graph()
    graph.parse(data=nquads, format="nt")
    return graph


def odrl_file(name):
    url, digest = ODRL_FILES[name]
    path = CACHE / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        with urlopen(url, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("unexpected content of " + url)
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return path


@lru_cache(maxsize=None)
def odrl_vocabulary():
    return turtle(odrl_file("ODRL22.ttl"))


@lru_cache(maxsize=None)
def odrl_shapes():
    return turtle(odrl_file("odrl-shapes.ttl"))


def expand_compact(policy_graph):
    expanded = Graph()
    expanded += policy_graph
    for policy in {s for link in RULE_LINKS for s in expanded.subjects(link, None)}:
        rules = [rule for link in RULE_LINKS for rule in expanded.objects(policy, link)]
        for prop in SHARED:
            for value in list(expanded.objects(policy, prop)):
                for rule in rules:
                    if (rule, prop, None) not in expanded:
                        expanded.add((rule, prop, value))
                expanded.remove((policy, prop, value))
    for permission in set(expanded.objects(None, ODRL.permission)):
        for duty in expanded.objects(permission, ODRL.duty):
            if not any((duty, prop, None) in expanded for prop in FUNCTIONS):
                for prop in FUNCTIONS:
                    for value in expanded.objects(permission, prop):
                        expanded.add((duty, prop, value))
    return expanded


def messages(report):
    found = []
    for result in report.subjects(RDF.type, SH.ValidationResult):
        found.extend(str(m) for m in report.objects(result, SH.resultMessage))
    return sorted(set(found))


def validate(policy_graph):
    data = expand_compact(policy_graph)
    data += load_profile()
    conforms, report, _ = pyshacl.validate(data, shacl_graph=load_shapes(), inference="none", advanced=True)
    return conforms, messages(report)


def validate_odrl(policy_graph):
    data = expand_compact(policy_graph)
    data += load_profile()
    for triple in odrl_vocabulary().triples((None, RDFS.subClassOf, None)):
        data.add(triple)
    for link in (ODRL.refinement, ODRL.constraint):
        for node in set(data.objects(None, link)):
            if (node, ODRL.leftOperand, None) in data:
                data.add((node, RDF.type, ODRL.Constraint))
    conforms, report, _ = pyshacl.validate(data, shacl_graph=odrl_shapes(), inference="none")
    return conforms, messages(report)


def check(path):
    graph = load_policy(path)
    findings = []
    for label, validator in (("profile", validate), ("odrl", validate_odrl)):
        conforms, found = validator(graph)
        if not conforms:
            findings.extend(f"[{label}] {m}" for m in found or ["does not conform"])
    return findings


def main(paths):
    failed = False
    for path in paths:
        findings = check(path)
        failed = failed or bool(findings)
        print(f"{path}: {'ok' if not findings else ''}")
        for finding in findings:
            print("  " + finding)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
