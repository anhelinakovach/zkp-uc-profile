import json

import pyshacl
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS, SKOS

import zkp_odrl as z

TERMS = {z.ZKP.verifyProof: z.ODRL.Action, z.ZKP.proofInterval: z.ODRL.LeftOperand, z.ZKP.provedRule: z.ODRL.LeftOperand}


def test_profile_declares_exactly_the_terms_of_the_article():
    profile = z.load_profile()
    assert set(profile.objects(URIRef(z.PROFILE_IRI), SKOS.member)) == set(TERMS)
    assert (URIRef(z.PROFILE_IRI), RDF.type, z.ODRL.Profile) in profile


def test_every_term_is_typed_defined_and_a_skos_concept():
    profile = z.load_profile()
    for term, kind in TERMS.items():
        assert (term, RDF.type, kind) in profile
        assert (term, RDF.type, SKOS.Concept) in profile
        assert (term, RDFS.isDefinedBy, URIRef(z.PROFILE_IRI)) in profile
        assert profile.value(term, SKOS.definition) is not None
        assert profile.value(term, SKOS.prefLabel) is not None


def test_verify_proof_reaches_use_through_included_in():
    graph = z.load_profile() + z.odrl_vocabulary()
    reached = set(graph.transitive_objects(z.ZKP.verifyProof, z.ODRL.includedIn))
    assert z.ODRL.use in reached


def test_profile_vocabulary_conforms_to_the_odrl_shapes():
    data = z.load_profile()
    for triple in z.odrl_vocabulary().triples((None, RDFS.subClassOf, None)):
        data.add(triple)
    conforms, _, text = pyshacl.validate(data, shacl_graph=z.odrl_shapes(), inference="none")
    assert conforms, text


def test_context_maps_the_terms_to_the_namespace():
    context = json.loads((z.ROOT / "context.jsonld").read_text())["@context"]
    assert context["zkp"] == z.PROFILE_IRI
    names = {key for key in context if key != "zkp"}
    assert {context[name].replace("zkp:", z.PROFILE_IRI) for name in names} == {str(t) for t in TERMS}


def test_shapes_parse():
    shapes = z.load_shapes()
    assert len(shapes) > 0
