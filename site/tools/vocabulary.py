"""Export ARGO terms as compact JSON. Run with Python 3.9+ and RDFLib 7.

python3 vocabulary.py /path/to/Argument-Ontology

Only named, directly asserted parents, domains and ranges are displayed.
owl:inverseOf is read in both directions. Missing text stays empty.
"""

import argparse
import csv
import json
import re
from pathlib import Path

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS


ARGO = "https://ncor-network.org/argo/"
KINDS = {"Class": "class", "ObjectProperty": "object", "AnnotationProperty": "annotation"}

# rdfs:label values verified against the files pinned by Tests/check.py.
# Cache these eight labels so the site build never needs network access.
CCO = "https://www.commoncoreontologies.org/"
BFO = "http://purl.obolibrary.org/obo/"
EXTERNAL_LABELS = {
    BFO + "BFO_0000002": "continuant",
    BFO + "BFO_0000176": "continuant part of",
    BFO + "BFO_0000178": "has continuant part",
    CCO + "ont00000005": "Act",
    CCO + "ont00000314": "Information Quality Entity",
    CCO + "ont00000958": "Information Content Entity",
    CCO + "ont00001816": "is output of",
    CCO + "ont00001986": "has output",
}


def _one(values, term, field):
    if len(values) > 1:
        raise ValueError(f"Multiple {field} values for {term}")
    return next(iter(values), "")


def _texts(graph, term, predicate):
    values = set()
    for literal in graph.objects(term, predicate):
        if not isinstance(literal, Literal):
            raise ValueError(f"Expected text for {term} {predicate}")
        if literal.language and literal.language.lower().split("-")[0] != "en":
            continue
        text = str(literal)
        if str(term) == ARGO + "ARG_00000009" and predicate == SKOS.definition:
            # The source splits "linguistic" across lines. Keep other hyphens.
            text = re.sub(r"\blin-\r?\n[ \t]*guistic\b", "linguistic", text)
        values.add(" ".join(text.split()))
    return sorted(values)


def vocabulary(root: Path) -> list:
    """Read the local OWL document and its identifier registry in numeric order."""
    root = Path(root)
    graph = Graph().parse(root / "Ontology" / "argo.ttl", format="turtle")
    labels = dict(EXTERNAL_LABELS)
    terms = {}
    old_ids = set()
    with (root / "Identifiers" / "registry.csv").open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            iri, old = row["ncor_iri"], row["legacy_iri"]
            kind = row["kind"]
            term = URIRef(iri)
            if not iri.startswith(ARGO) or not re.fullmatch(r"ARG_[0-9]{8}", iri[len(ARGO):]):
                raise ValueError(f"Invalid ARGO identifier {iri}")
            if term in terms or not old or old in old_ids:
                raise ValueError(f"Duplicate or missing registry identifier for {iri}")
            if kind not in KINDS or (term, RDF.type, OWL[kind]) not in graph:
                raise ValueError(f"Registry and ontology disagree on the kind of {iri}")
            label = _one(_texts(graph, term, RDFS.label), term, "label")
            if label != row["label"]:
                raise ValueError(f"Registry and ontology disagree on the label for {iri}")
            labels[iri] = label
            terms[term] = (KINDS[kind], old)
            old_ids.add(old)

    declared = {s for kind in KINDS for s in graph.subjects(RDF.type, OWL[kind])
                if isinstance(s, URIRef) and str(s).startswith(ARGO)}
    if not declared or declared != set(terms):
        raise ValueError(f"Review registry coverage for {sorted(declared ^ set(terms))}")

    def named(values):
        result = []
        for value in set(values):
            if isinstance(value, URIRef):
                label = labels.get(str(value))
                if not label:
                    raise ValueError(f"Missing label for referenced term {value}")
                result.append(label)
        return sorted(result)

    records = []
    for term, (kind, old) in sorted(terms.items()):
        parent = RDFS.subClassOf if kind == "class" else RDFS.subPropertyOf
        inverses = set(graph.objects(term, OWL.inverseOf)) | set(graph.subjects(OWL.inverseOf, term))
        records.append({
            "id": str(term)[len(ARGO):],
            "kind": kind,
            "label": labels[str(term)],
            "definition": _one(_texts(graph, term, SKOS.definition), term, "definition"),
            "alt": _texts(graph, term, SKOS.altLabel),
            "parent": named(graph.objects(term, parent)),
            "inverse": _one(named(inverses), term, "inverse"),
            "domain": named(graph.objects(term, RDFS.domain)),
            "range": named(graph.objects(term, RDFS.range)),
            "legacy": old,
            "example": "\n".join(_texts(graph, term, SKOS.example)),
        })
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Read ARGO from a local checkout.")
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    print(json.dumps(vocabulary(parser.parse_args().root), ensure_ascii=False, separators=(",", ":")))
