# ZKP-UC ODRL profile

The Zero-Knowledge Proof Usage-Control profile for ODRL 2.2, its SHACL shapes, the agreements of the industrial use case as examples, a validator, and the files that publish the profile at `https://w3id.org/zkp-uc/v1/`.

The profile marks the constraints of a rule whose compliance must be kept covered by zero-knowledge compliance attestations recorded on a distributed ledger. It defines the following three terms.

| Term | Type | Use |
| --- | --- | --- |
| `zkp:verifyProof` | Action | The duty to keep the constraints of a rule covered by compliance attestations, as a duty of a permission or as a policy-level obligation |
| `zkp:proofInterval` | Left operand | The time elapsed since the latest accepted attestation for the covered rule, against an `xsd:dayTimeDuration` |
| `zkp:provedRule` | Left operand | In a refinement of a `zkp:verifyProof` obligation, the `uid` of the rule whose constraints the attestations cover |

## Contents

| Path | Content |
| --- | --- |
| `profile.ttl` | Vocabulary of the profile, the source of every other serialization |
| `profile.jsonld`, `profile.rdf` | The vocabulary in JSON-LD and RDF/XML |
| `context.jsonld` | JSON-LD context with the terms of the profile |
| `shapes.ttl` | SHACL shapes of the rules of the profile |
| `prof.ttl` | Description of the profile and its resources in the W3C Profiles Vocabulary |
| `index.html` | Specification page |
| `examples/` | The three agreements of the use case, `patterns/` with one agreement for every policy pattern, and `negative/` with policies that the shapes reject |
| `tools/` | Validator, generator of the derived files, and the ODRL context the validator reads offline |
| `tests/` | Tests of the vocabulary, the examples, the site and the redirect rules |
| `w3id/` | Redirect rules of the namespace, as registered on w3id.org |

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
.venv/bin/python -m pytest
```

## Validate a policy

```sh
.venv/bin/python tools/zkp_odrl.py examples/agr3.jsonld
```

The command prints `ok` or the findings of two checks. Findings labelled `[profile]` come from the SHACL shapes of the profile, and findings labelled `[odrl]` from the SHACL shapes of the ODRL Information Model that the repository w3c/poe publishes. A policy in compact form is expanded first, as the Information Model defines. The first run downloads the ODRL 2.2 vocabulary and shapes, pinned by commit and SHA-256, into `.cache/odrl`.

## Regenerate the derived files

```sh
.venv/bin/python tools/build.py
```

`profile.jsonld`, `profile.rdf`, `prof.ttl` and `index.html` are generated from `profile.ttl`, `shapes.ttl` and the examples. The tests fail when a committed derived file differs from its generator output.

## Publication

The repository root is served by GitHub Pages at `https://anhelinakovach.github.io/zkp-uc-profile/`. `w3id/ids/zkp-uc/.htaccess` redirects the namespace by content negotiation to the specification, to `profile.ttl` for `text/turtle`, to `profile.rdf` for `application/rdf+xml`, and to `context.jsonld` for `application/ld+json`, so that the namespace also serves as a JSON-LD context. Term IRIs redirect to their section of the specification.

## Licences

The profile, its documents and the code of this repository are licensed under CC BY 4.0. `tools/contexts/odrl.jsonld` and the downloaded ODRL files come from the W3C repositories w3c/poe and w3c/odrl, under the W3C Software and Document License.
