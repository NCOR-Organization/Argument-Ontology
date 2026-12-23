# Using ARGO

[Project overview](../README.md) · [OWL ontology](../Ontology/argo.ttl) · [Term registry](../Identifiers/registry.csv)

## Load the ontology

Run `python3 Tests/check.py --imports-only` from the repository root with Python 3.9 or later and `curl`. The script verifies the downloaded files against SHA-256 checksums. This step needs no Java installation.

Open [argo.ttl](../Ontology/argo.ttl) in an OWL editor. Use [catalog-v001.xml](../Ontology/catalog-v001.xml) in the same directory to resolve imports. The expected set contains seven ontologies.

- ARGO directly imports BFO 2020 and the [CCO 2.2](https://github.com/CommonCoreOntology/CommonCoreOntologies/releases/tag/v2.2) Event Ontology.
- Event brings in Information Entity, Geospatial, Time and Extended Relation. These five CCO modules share BFO.

The catalog maps the imports to local files in `Ontology/imports/cco-2.2/`. A tool that skips the catalog may follow an unversioned import to a different release. The older `Ontology/imports/ice.ttl` extract is unused.

## Find arguments that share a conclusion

Load [argoTestCase.ttl](../Tests/argoTestCase.ttl) into the default graph of a SPARQL query tool. The example includes the assertions needed for this query, so no reasoner is required.

```sparql
PREFIX argo: <https://ncor-network.org/argo/>
SELECT ?first ?second ?conclusion WHERE {
  ?first  argo:ARG_00000021 ?conclusion .
  ?second argo:ARG_00000021 ?conclusion .
  FILTER (STR(?first) < STR(?second))
}
```

`ARG_00000021` means **has conclusion**. The filter removes self-pairs and keeps each pair once. The result has one row, shown here with `ex:` standing for `http://www.github/argumentsontology/`.

| first | second | conclusion |
|---|---|---|
| `ex:AB` | `ex:AC` | `ex:AB3` |

The example also shows how one conclusion can become a premise. `ex:AA3` is the conclusion of `ex:AA` and a premise of `ex:AC`. The data gives no reason to infer that `ex:AA3` is a premise of `ex:AB`.

## Read the model

An argument is an information content entity. It has at least one premise or supposition and exactly one conclusion. The act of creating the argument is a process. ARGO relates that act to its output through **creates**. The conclusion is part of the argument.

| ARGO term | Identifier | CCO 2.2 parent |
|---|---|---|
| argument | `ARG_00000001` | Information Content Entity |
| sentence content | `ARG_00000003` | Information Content Entity |
| expression | `ARG_00000009` | Information Quality Entity |
| language act | `ARG_00000011` | Act |
| creates | `ARG_00000027` | has output |
| is created by | `ARG_00000028` | is output of |

OWL allows an argument to have an unnamed conclusion. Two different names can also denote the same individual. The tests explicitly distinguish individuals when checking that two arguments can share a conclusion and that one argument cannot have two distinct conclusions.

## Migrate existing data

The [registry](../Identifiers/registry.csv) lists each term's type, label, former IRI and current IRI. Back up your data and keep the original queries for comparison.

### Applications that use OWL reasoning

Load [legacy.ttl](../Ontology/legacy.ttl) with the catalog in place. It uses the old ontology IRI, imports current ARGO and declares equivalences for 16 classes and 22 object properties. Remove any competing catalog entry for the previous ontology file so only the compatibility file resolves the old IRI. The two files share an ontology IRI and should never be loaded together.

### RDF data and SPARQL queries

1. Match complete IRIs against `legacy_iri` and substitute the corresponding `ncor_iri` in RDF terms and queries. A prefix change alone misses the numbered names and the hash in `http://www.github/argumentsontology#complexargument`.
2. Include the old annotation property `http://www.github/argumentsontology/example` if present. Its replacement is `ARG_00000039`. The OWL equivalences apply only to classes and object properties.
3. Leave individual IRIs alone, including the eight in the example. Compare the original and migrated query results. OWL equivalence by itself leaves the stored triples unchanged.

Use the [current checks](../Tests/sparql) with the current ontology. For comparison, the [previous revision](https://github.com/NCOR-Organization/Argument-Ontology/tree/0435053f8230c4d6a008efd9095995311061a943) contains the legacy ontology and matching queries.

## Run the checks

The full suite requires Python 3.9 or later, `curl` and a JDK 17 or later. Run it from the repository root.

```sh
python3 Tests/check.py
```

The first run prepares the imports and downloads ROBOT 1.9.5. The script checks the SHA-256 digest of each dependency before use. After the first successful run, use `python3 Tests/check.py --offline` without network access.

- Each of the [four SPARQL checks](../Tests/sparql) must return zero rows on ARGO and detect a corresponding defect in an in-memory copy.
- HermiT checks consistency, satisfiability of named classes, the expected CCO ancestry of all 16 ARGO classes, the shared conclusion example and the creation relations in both directions.
- The suite checks all 39 registry entries and tests reasoning with the old and new identifiers.

**Known limitation.** In the pinned CCO 2.2 imports, seven uses of the undeclared annotation property `skos:changeNote` cause OWL 2 DL profile violations. The suite checks that ARGO and the compatibility file add no further violations. The complete import closure remains outside OWL 2 DL. These checks cover the specified CCO 2.2 modules. They do not establish compatibility with other CCO versions or validate the separate first-order theory.

## License

The ARGO ontology and other ARGO documents in this repository are licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](../LICENSE).
Imported ontologies and other third-party materials retain their own license terms.
