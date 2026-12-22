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

- The [four SPARQL checks](Tests/sparql) each return zero rows against ARGO.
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
The documents contained in this repository are licensed under the terms of the Creative Commons Attribution 4.0 International (CC BY 4.0) license.
