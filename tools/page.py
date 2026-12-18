import html
import json
from pathlib import Path

from rdflib import Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://w3id.org/zkp-uc/v1/"
ODRL = Namespace("http://www.w3.org/ns/odrl/2/")
ZKP = Namespace(BASE)
TERMS = [ZKP.verifyProof, ZKP.proofInterval, ZKP.provedRule]
KINDS = {ODRL.Action: "Action", ODRL.LeftOperand: "Left operand"}
PATTERNS = [
    ("access-count", "Access count", "1", "(count, lteq, a_max)"),
    ("rate-limit", "Rate limit", "1", "(count, lteq, b_max) with a rate unit"),
    ("time-restriction", "Time restriction", "1", "(dateTime, gteq, t_min) and (dateTime, lteq, t_max)"),
    ("data-amount", "Amount of data", "1", "(count, lteq, v_max) on use refined by (unitOfCount, eq, MiB)"),
    ("concurrent-connections", "Concurrent connections", "1", "(count, lteq, s_max) on use refined by (unitOfCount, eq, concurrent connections)"),
    ("bandwidth", "Bandwidth", "1", "(ds:bandwidth, lteq, bw_max) in megabits per second"),
    ("processing-power", "Processing power", "1", "(meteredTime, lteq, p_max)"),
    ("data-freshness", "Data freshness", "1", "obligation ds:update with (timeInterval, eq, Δt_max), covered through zkp:provedRule"),
    ("combined", "Access count and rate limit", "1", "both constraints in one permission"),
    ("location-restriction", "Location restriction", "2", "(spatial, isPartOf, area IRI)"),
    ("payment-obligation", "Payment obligation", "2", "compensate duty refined by (payAmount, eq, pa_due) with its currency in unit"),
]


def esc(text):
    return html.escape(str(text), quote=True)


def code(text):
    return f"<code>{esc(text)}</code>"


def curie(node):
    text = str(node)
    for prefix, ns in (("zkp", BASE), ("odrl", str(ODRL))):
        if text.startswith(ns):
            return prefix + ":" + text[len(ns):]
    return text


def link(node):
    text = str(node)
    if text.startswith(BASE):
        return f'<a href="#{text[len(BASE):]}">{code(curie(node))}</a>'
    if text.startswith(str(ODRL)):
        return f'<a href="https://www.w3.org/TR/odrl-vocab/#term-{text[len(str(ODRL)):]}">{code(curie(node))}</a>'
    return f'<a href="{esc(text)}">{esc(text)}</a>'


def one(graph, node, prop):
    return next(iter(graph.objects(node, prop)), None)


def term_section(graph, term):
    name = str(term)[len(BASE):]
    kind = next(KINDS[t] for t in graph.objects(term, RDF.type) if t in KINDS)
    rows = [("IRI", code(term)), ("Type", f"{kind} ({link(next(t for t in graph.objects(term, RDF.type) if t in KINDS))})"),
            ("Definition", esc(one(graph, term, SKOS.definition))), ("Note", esc(one(graph, term, SKOS.note)))]
    for prop, label in ((ODRL.includedIn, "Included in"), (RDFS.seeAlso, "See also")):
        values = sorted(graph.objects(term, prop))
        if values:
            rows.append((label, ", ".join(link(v) for v in values)))
    body = "".join(f"<tr><th>{label}</th><td>{value}</td></tr>" for label, value in rows)
    return (f'<section class="term" id="{name}"><h3>{code(curie(term))}</h3>'
            f'<div class="scroll"><table>{body}</table></div></section>')


def example(path):
    text = path.read_text().rstrip("\n")
    return (f'<h3 id="example-{path.stem}">{esc(path.stem)}</h3>'
            f'<p><a href="examples/{path.name}">examples/{path.name}</a></p><pre><code>{esc(text)}</code></pre>')


def pattern_rows():
    rows = []
    for stem, name, category, constraint in PATTERNS:
        path = ROOT / "examples" / "patterns" / f"{stem}.jsonld"
        rows.append(
            f'<tr id="pattern-{stem}"><td>{esc(name)}</td><td>Cat. {category}</td><td>{code(constraint)}</td>'
            f'<td><a href="examples/patterns/{path.name}">{esc(path.name)}</a></td></tr>')
    details = "".join(
        f'<details><summary>{esc(name)}</summary><pre><code>'
        f'{esc((ROOT / "examples" / "patterns" / f"{stem}.jsonld").read_text().rstrip())}</code></pre></details>'
        for stem, name, _, _ in PATTERNS)
    return "".join(rows), details


def render(graph, examples):
    zkp = URIRef(BASE)
    title = one(graph, zkp, DCTERMS.title)
    meta = [("Identifier and namespace", code(BASE)), ("Version", esc(one(graph, zkp, OWL.versionInfo))),
            ("Issued", esc(one(graph, zkp, DCTERMS.issued))), ("Modified", esc(one(graph, zkp, DCTERMS.modified))),
            ("Profile of", '<a href="https://www.w3.org/TR/odrl-model/">ODRL Information Model 2.2</a> and '
                           '<a href="https://www.w3.org/TR/odrl-vocab/">ODRL Vocabulary &amp; Expression 2.2</a>'),
            ("Preferred prefix", code("zkp")),
            ("License", f'<a href="{esc(one(graph, zkp, DCTERMS.license))}">CC BY 4.0</a>')]
    meta_html = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in meta)
    summary = "".join(
        f'<tr><td><a href="#{str(t)[len(BASE):]}">{code(curie(t))}</a></td>'
        f'<td>{next(KINDS[k] for k in graph.objects(t, RDF.type) if k in KINDS)}</td>'
        f'<td>{esc(one(graph, t, SKOS.definition))}</td></tr>' for t in TERMS)
    terms = "".join(term_section(graph, t) for t in TERMS)
    shapes = sorted({str(m) for m in graph.objects(None, URIRef("http://www.w3.org/ns/shacl#message"))})
    conformance = "".join(f"<li>{esc(m)}.</li>" for m in shapes)
    examples_html = "".join(example(p) for p in examples)
    pattern_table, pattern_details = pattern_rows()
    downloads = [("profile.ttl", "Vocabulary, Turtle"), ("profile.jsonld", "Vocabulary, JSON-LD"),
                 ("profile.rdf", "Vocabulary, RDF/XML"), ("context.jsonld", "JSON-LD context"),
                 ("shapes.ttl", "SHACL shapes"), ("prof.ttl", "Profile description, W3C PROF")]
    downloads_html = "".join(f'<tr><td><a href="{f}">{code(f)}</a></td><td>{d}</td></tr>' for f, d in downloads)
    style = (ROOT / "tools" / "style.css").read_text()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="alternate" type="text/turtle" href="profile.ttl">
<link rel="alternate" type="application/ld+json" href="profile.jsonld">
<link rel="alternate" type="application/rdf+xml" href="profile.rdf">
<style>
{style}</style>
</head>
<body>
<header>
<h1>{esc(title)}</h1>
<p class="status">ODRL profile, version {esc(one(graph, zkp, OWL.versionInfo))}</p>
<dl class="meta">{meta_html}</dl>
<nav><ul>
<li><a href="#overview">Overview</a></li><li><a href="#terms">Terms</a></li><li><a href="#policies">Writing a policy</a></li>
<li><a href="#semantics">Semantics</a></li><li><a href="#alignment">Alignment with ODRL 2.2</a></li>
<li><a href="#conformance">Conformance</a></li><li><a href="#examples">Examples</a></li><li><a href="#patterns">Policy patterns</a></li>
<li><a href="#changes">Changes</a></li><li><a href="#downloads">Downloads</a></li>
</ul></nav>
</header>
<main>
<h2 id="overview">Overview</h2>
<p>{esc(one(graph, zkp, DCTERMS.description))}</p>
<p>A policy that uses the profile declares <code>{BASE}</code> in its <code>profile</code> property, as the ODRL Information Model requires. The constraints of the covered rule are the ODRL constraints that the agreement already states. The profile adds only the duty to keep them covered by attestations, how often an attestation is due, and, for an obligation, which rule it covers.</p>
<div class="scroll"><table><tr><th>Term</th><th>Type</th><th>Definition</th></tr>{summary}</table></div>

<h2 id="terms">Terms</h2>
{terms}

<h2 id="policies">Writing a policy</h2>
<p>A <code>zkp:verifyProof</code> duty is written in one of two places.</p>
<ul>
<li><strong>Duty of a permission.</strong> The duty covers the constraints of the permission it is attached to. Its assignee, by default the assignee of the permission, keeps them covered.</li>
<li><strong>Policy-level obligation.</strong> An obligation cannot carry a duty in ODRL, because <code>odrl:duty</code> relates a Duty to a Permission only. A rule such as an obligation of the provider is therefore covered by a second obligation whose action is <code>zkp:verifyProof</code>, refined by <code>zkp:provedRule</code> with the <code>uid</code> of the covered rule. In ODRL JSON-LD, a refined action is written with <code>rdf:value</code>.</li>
</ul>
<pre><code>{esc(json.dumps({"action": [{"rdf:value": {"@id": "zkp:verifyProof"}, "refinement": [{"leftOperand": "zkp:provedRule", "operator": "eq", "rightOperand": {"@id": "urn:agreement:a3:freshness"}}]}], "constraint": [{"leftOperand": "zkp:proofInterval", "operator": "lteq", "rightOperand": {"@value": "PT30M", "@type": "xsd:dayTimeDuration"}}]}, indent=2))}</code></pre>
<p>A <code>zkp:proofInterval</code> constraint on the duty or obligation sets how often an attestation is due. Without it, an attestation is due after every transfer.</p>

<h2 id="semantics">Semantics</h2>
<p>Following the ODRL Information Model, a Duty is fulfilled if all its constraints are satisfied and its action, with all refinements satisfied, has been exercised. The action <code>zkp:verifyProof</code> is exercised by submitting a compliance attestation for the covered rule that the ledger accepts, and the constraint <code>zkp:proofInterval lteq D</code> is satisfied while the time elapsed since the latest accepted attestation does not exceed <code>D</code>. A <code>zkp:verifyProof</code> duty therefore remains satisfied as long as valid attestations are submitted within the agreed interval, and lapses once the latest attestation expires. When attached to a permission, it acts as a standard ODRL pre-condition, so the duty must be satisfied whenever the permission is exercised. In both forms, the duty binds its assignee.</p>

<h2 id="alignment">Alignment with ODRL 2.2</h2>
<ul>
<li><code>zkp:verifyProof</code> is an instance of <code>odrl:Action</code> and <code>skos:Concept</code>, and is included in <code>odrl:use</code>, as the Information Model requires every new action to reach <code>odrl:use</code> or <code>odrl:transfer</code> through <code>odrl:includedIn</code>. The duty actions of the ODRL vocabulary, such as <code>odrl:compensate</code> and <code>odrl:inform</code>, are included in <code>odrl:use</code> in the same way.</li>
<li><code>zkp:proofInterval</code> and <code>zkp:provedRule</code> are instances of <code>odrl:LeftOperand</code> and <code>skos:Concept</code>.</li>
<li><code>zkp:proofInterval</code> differs from <code>odrl:timeInterval</code>, which states a recurring period of the action with the <code>eq</code> operator. <code>zkp:proofInterval</code> bounds the time since the latest accepted attestation, so a late attestation lapses the duty, and an early one restarts the interval.</li>
<li><code>zkp:provedRule</code> refers to a rule by its <code>uid</code>, which ODRL allows on every Rule so that other rules can reference it.</li>
<li>The examples conform to the SHACL shapes of the ODRL Information Model published in <a href="https://github.com/w3c/poe">w3c/poe</a>.</li>
</ul>

<h2 id="conformance">Conformance</h2>
<p>A policy conforms to the profile if it conforms to the ODRL Information Model and to the <a href="shapes.ttl">SHACL shapes</a> of the profile, which check the following.</p>
<ul>{conformance}</ul>

<h2 id="examples">Examples</h2>
<p>The three agreements of the industrial use case. Agreement 3 combines a permission duty with a 24-hour interval and an obligation of the provider that a second obligation covers every 30 minutes through <code>zkp:provedRule</code>. Agreement 2 omits the interval, so an attestation is due after every transfer. The party identifiers are placeholders.</p>
{examples_html}

<h2 id="patterns">Policy patterns</h2>
<p>One complete agreement for every policy pattern that the circuits enforce, each with the constraint of the pattern under a <code>zkp:verifyProof</code> duty with a 24-hour interval, except data freshness, which a <code>zkp:verifyProof</code> obligation covers every 30 minutes. Category 1 patterns are measured by the proving party, and category 2 patterns are certified by a trusted attester. Refined actions use the <code>rdf:value</code> form of the ODRL Information Model, and units, areas and currencies are IRIs.</p>
<div class="scroll"><table><tr><th>Pattern</th><th>Category</th><th>ODRL constraint</th><th>Agreement</th></tr>{pattern_table}</table></div>
{pattern_details}

<h2 id="changes">Changes</h2>
<p>Version 1.1.0 adds <code>zkp:provedRule</code>, restricts <code>zkp:verifyProof</code> to a duty of a permission or a policy-level obligation, defines <code>zkp:proofInterval</code> as the time elapsed since the latest accepted attestation, declares <code>zkp:verifyProof</code> as included in <code>odrl:use</code>, and adds the SHACL shapes and one example agreement for every policy pattern. Policies that used <code>zkp:verifyProof</code> as a duty of a permission are unchanged.</p>

<h2 id="downloads">Downloads</h2>
<div class="scroll"><table><tr><th>File</th><th>Content</th></tr>{downloads_html}</table></div>
<p>The identifier <code>{BASE}</code> resolves by content negotiation to this page, to <code>profile.ttl</code> for <code>text/turtle</code>, and to <code>context.jsonld</code> for <code>application/ld+json</code>, so that the namespace can be used as a JSON-LD context. Each term IRI resolves to its section of this page.</p>
</main>
</body>
</html>
"""
