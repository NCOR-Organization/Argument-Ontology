# Argument Ontology (ARGO)

Although the last decade has seen a proliferation of ontological approaches to
arguments, many of them employ ad hoc solutions to representing arguments, lack
interoperability with other ontologies, or cover arguments only as part of a broader approach to
evidence. To provide a better ontological representation of arguments, we present the Arguments
Ontology (ArgO), a small ontology for arguments that is designed to be imported and easily
extended by researchers who work in different upper-level ontology frameworks, different
logics, and different approaches to argument evaluation. ArgO utilizes Basic Formal Ontology
(BFO) as an upper-level ontology, and may be used alongside other commonly used ontologies
in the BFO framework, including both the Information Artifact Ontology (IAO) and the
Information Entity Ontology (INFO). Critically, our proposal is principled, based on rigorous
definitions and formal axioms out of which characterizations of arguments naturally fall. It is our
hope that ArgO may assist researchers in many projects, including: integrating heterogeneous
sources of evidence, structuring the content of semantic wikis, and enhancing semantic
reasoning.

## ARGO identifiers

The ontology IRI and term namespace are `https://ncor-network.org/argo/`.
The [registry](Identifiers/registry.csv) gives the exact old and new IRIs of
the 16 classes, 22 object properties and one annotation property. Numbers
are permanent within this scheme and do not encode a class hierarchy. Labels
can be revised independently. Keep all published rows and never recycle a number.

| Label | Local name |
|---|---|
| Argument | `ARG_00000001` |
| Complex Argument | `ARG_00000002` |
| Expression | `ARG_00000009` |
| has premise | `ARG_00000017` |
| has conclusion | `ARG_00000021` |

### Existing applications

- **OWL.** Use [legacy.ttl](Ontology/legacy.ttl) with the XML catalog to read
  old terms. It has the former ontology IRI and imports the NCOR ontology.
  It maps the 16 classes and 22 object properties through equivalence. Avoid
  loading the old ontology file alongside this compatibility file.
- **RDF and SPARQL.** Back up the graph and use the registry for exact IRI
  substitution. A prefix-only change misses the numbered names and
  `http://www.github/argumentsontology#complexargument`. Rewrite the unused
  annotation property explicitly if your data uses it. The eight example
  individual names stay unchanged. OWL equivalence does not rewrite raw RDF.
  Use the updated [SPARQL checks](Tests/sparql) with the NCOR file, or use the
  [previous queries and ontology together](https://github.com/NCOR-Organization/Argument-Ontology/tree/0435053f8230c4d6a008efd9095995311061a943)
  for a legacy graph.
- **Public resolution.** Use the catalog for reproducible local resolution.
  Before publishing a release, configure the NCOR site to serve or redirect
  the ontology and all 39 term IRIs to the reviewed RDF and documentation.
  This repository does not deploy the NCOR site.

For example, run this query on the updated example graph to find arguments
with a common conclusion. The result contains AB and AC sharing AB3.

```sparql
PREFIX argo: <https://ncor-network.org/argo/>
SELECT ?first ?second ?conclusion WHERE {
  ?first  argo:ARG_00000021 ?conclusion .
  ?second argo:ARG_00000021 ?conclusion .
  FILTER (STR(?first) < STR(?second))
}
```

## Open ARGO with CCO 2.2

This revision imports BFO and the [CCO 2.2](https://github.com/CommonCoreOntology/CommonCoreOntologies/releases/tag/v2.2)
Event Ontology. Its dependencies include Information Entity, Geospatial, Time and
Extended Relation. The catalog pins all five CCO modules and BFO to local files.

From the repository root, run `python3 Tests/check.py --imports-only` with Python 3.9+
and curl. Open [Ontology/argo.ttl](Ontology/argo.ttl) with the adjacent
[XML catalog](Ontology/catalog-v001.xml). The old standalone ICE extract is unused.
A consumer that ignores the catalog may resolve unversioned imports to a newer release.

## Verify the alignment

Run `python3 Tests/check.py` with a JDK 17 or later. The first run also prepares
the imports and downloads ROBOT 1.9.5. The script verifies SHA-256 checksums before use.
For later runs without network access, use `python3 Tests/check.py --offline`.

- The [four SPARQL checks](Tests/sparql) each return zero rows against ARGO
  and detect a corresponding defect injected into an in-memory copy.
- HermiT checks consistency, zero unsatisfiable named classes and the expected
  CCO ancestors of all 16 classes. In particular, Sentence inherits Information
  Quality Entity through Expression, and Language Act inherits Act.
- In the [example](Tests/argoTestCase.ttl), AB and AC can be distinct and share
  AB3. Having AA3 as a premise of AC does not entail that AA3 is a premise of AB.
  Adding two explicitly different conclusions to AB must cause inconsistency.
- An act that creates an argument has the argument as its CCO output. An
  argument's conclusion remains a part of the argument. The test checks both
  directions of the creation relationship.
- The imported CCO 2.2 modules use `skos:changeNote` seven times without a
  declaration. The test compares the OWL 2 DL profile against that dependency
  baseline and fails on any new violation. The full closure remains outside the profile.

The tests concern the OWL files. The first-order materials have a separate scope.

## License

The ARGO ontology and other ARGO documents in this repository are licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
Imported ontologies and other third-party materials retain their own license terms.
