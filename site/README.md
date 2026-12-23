# Maintain the ARGO project page

The [public page](https://ncor-network.org/argo/) and the RDF responses share a single Cloudflare Worker. This keeps the ontology, browser view and term redirects on the same revision. GitHub stores the sources. Merging a change does not deploy it.

## Source files

| File | Purpose |
| --- | --- |
| [page.html](page.html), [style.css](style.css), [explore.js](explore.js) | Page template, layout, term filtering, linked definitions and clipboard controls |
| [socrates.ttl](socrates.ttl) | Worked example used by the diagram and the Turtle view |
| [tools/vocabulary.py](tools/vocabulary.py) | Match the [registry](../Identifiers/registry.csv) to the [OWL file](../Ontology/argo.ttl) |
| [tools/render_page.py](tools/render_page.py) | Embed the terms, example, scripts, styling, illustration and fonts in one HTML file |
| [tools/resolver.py](tools/resolver.py) | Build the Worker, serialize RDF/XML and check graph equivalence |
| [tools/test_worker.mjs](tools/test_worker.mjs) | Exercise the Worker locally with browser and RDF client requests |

Edit the ontology and registry to correct a term. The page displays direct named parents, domains and ranges when present. It also follows inverse statements in both directions. It does not display every OWL restriction. An absent definition stays absent. If a change adds an external parent, verify its label against the pinned imports and update the external label table in the vocabulary script.

## Test and preview

Use Python 3.9 or later with pip, Git and Node.js 18 or later. The builder uses an available RDFLib 7 installation or loads hash-checked wheels into a temporary directory. The [ontology checks](../docs/usage.md#run-the-checks) also need curl and JDK 17 or later.

From the repository root, run

```sh
python3 Tests/check.py
python3 site/tools/build_site.py --check
python3 site/tools/build_site.py --preview "$HOME/Downloads/ARGO-preview"
```

Open the generated `index.html`. Search by name, paste an old identifier, follow an inverse property, switch between Diagram and Turtle, and check the page at a phone width. The preview uses the working files. GitHub links refer to the last committed revision.

## Publish a tested revision

1. Start from a clean checkout of the merged revision. Record the currently deployed Worker version for rollback. Run the ontology checks and then `python3 site/tools/build_site.py --prepare`. On macOS, add `--copy` to copy the Worker code.
2. Review the output in `~/Downloads/ARGO-Site-<commit prefix>/`. The folder contains the generated page, Worker and checksum manifest.
3. In Cloudflare, open the existing `argo-resolver` Worker, replace its code with the complete contents of `worker.mjs`, and deploy. Retain both route patterns below. No DNS or zone-wide route changes are needed.
4. From the same clean commit, run `python3 site/tools/build_site.py --verify`. If verification fails after publication, inspect the failing URL and response. Restore the previous Worker version if the page or RDF responses are broken, and repeat verification using the matching previous checkout.

| Route | Expected behavior |
| --- | --- |
| `ncor-network.org/argo` | HTTP 308 to the ontology IRI with the trailing slash |
| `ncor-network.org/argo/*` | HTML for browsers, Turtle by default, RDF/XML by request, and 303 redirects for known terms |

The resolver also serves [Turtle](https://ncor-network.org/argo/argo.ttl), [RDF/XML](https://ncor-network.org/argo/argo.rdf) and the [registry](https://ncor-network.org/argo/registry.csv) directly. A missing term returns HTTP 404. Keep downloads and generated files outside the repository.

## Artwork and fonts

The engraved philosopher is an original AI-generated illustration for this page. [DM Sans](assets/dmsans-license.txt) and [Newsreader](assets/newsreader-license.txt) are served locally under the SIL Open Font License 1.1. Their notices are included in the generated HTML.
