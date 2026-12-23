# Contributing to ARGO

For a modeling question or bug, [open an issue](https://github.com/NCOR-Organization/Argument-Ontology/issues/new). Include the term IRIs, the smallest example that shows the problem and the inference or query result you expected.

## Prepare a change

1. Start from the current `master` branch. Edit [Ontology/argo.ttl](Ontology/argo.ttl) for changes to the OWL model.
2. Preserve published identifiers. The numbers in the [registry](Identifiers/registry.csv) are permanent and independent of the class hierarchy. Keep existing mappings when labels change. Never reuse a number.
3. Check the effect on [legacy mappings](Ontology/legacy.ttl), [example data](Tests/argoTestCase.ttl) and [SPARQL checks](Tests/sparql). Add a small example for a new inference or a regression.
4. Run `python3 Tests/check.py` from the repository root. See the [usage guide](docs/usage.md#run-the-checks) for prerequisites, offline use and known import limitations. Keep downloaded dependencies out of commits.

In the pull request, describe what changes for users, which inferences should change and how you tested them. Include migration guidance when existing data or queries need an update.

## Related research

The [first-order axioms and proof](Axioms) and [diagrams](Diagrams) document the reasoning behind the ontology. Some use earlier terminology. The automated suite tests the OWL files. When proposing a change to the first-order theory, include the relevant assumptions and a way to reproduce the result.

## Page and identifiers

When changing terms, the registry or the site, run `python3 site/tools/build_site.py --check` with Node.js 18 or later. The [site guide](site/README.md) describes previewing the page, testing content negotiation and updating the deployed Worker.

Earlier drafts and model finder output are retained in the [archive](docs/archive/README.md).
