# Argument Ontology (ARGO)

ARGO is an OWL ontology for representing arguments, their premises and conclusions, and the acts of creating and presenting them.

Consider two arguments for the conclusion that the library is closed. One cites the holiday schedule. The other cites a notice on the door. In ARGO, both arguments can share the same conclusion while retaining their own premises.

[Project page](https://ncor-network.org/argo/) · [Ontology](Ontology/argo.ttl) · [Identifier registry](Identifiers/registry.csv) · [Usage guide](docs/usage.md)

## Open ARGO with CCO 2.2

This development version uses Basic Formal Ontology (BFO) and five modules from [Common Core Ontologies 2.2](https://github.com/CommonCoreOntology/CommonCoreOntologies/releases/tag/v2.2).

1. Download or clone this repository. From its root, run the following command with Python 3.9 or later and `curl` installed.

   ```sh
   python3 Tests/check.py --imports-only
   ```

2. Open [Ontology/argo.ttl](Ontology/argo.ttl) with the adjacent [XML catalog](Ontology/catalog-v001.xml). Keep the downloaded imports in place.
3. Try the [shared conclusion query](docs/usage.md#find-arguments-that-share-a-conclusion) on the [example data](Tests/argoTestCase.ttl).

The [CCO candidate review](https://github.com/CommonCoreOntology/CommonCoreOntologies/issues/990) identifies the exact ARGO revision submitted for evaluation.

## ARGO identifiers

The ontology IRI and term namespace are `https://ncor-network.org/argo/`. The [registry](Identifiers/registry.csv) maps all 39 original terms to their NCOR identifiers. If you use earlier IRIs, see [Migrate existing data](docs/usage.md#migrate-existing-data).

## Verify the alignment

With a JDK 17 or later installed, run `python3 Tests/check.py`. The [test guide](docs/usage.md#run-the-checks) covers offline use and known OWL 2 DL profile issues in the CCO imports.

See [Contributing](CONTRIBUTING.md) for how to propose a change, run the checks and find the first-order axioms and diagrams.

## License

The ARGO ontology and other ARGO documents in this repository are licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).
Imported ontologies and other third-party materials retain their own license terms.
