"""Render a standalone ARGO page with navigable term anchors, even without JS."""
import base64
from html import escape as h
from pathlib import Path
import re
from rdflib import Graph, URIRef, Namespace
from rdflib.namespace import RDF
from displays import gallery
from vocabulary import vocabulary, EXTERNAL_LABELS

REPO = "https://github.com/NCOR-Organization/Argument-Ontology"
BASE = "https://ncor-network.org/argo/"
EXTERNAL = {name: iri for iri, name in EXTERNAL_LABELS.items()}
KINDS = {"class": "Class", "object": "Object property", "annotation": "Annotation property"}


def icon(name):
    return '<svg aria-hidden="true" class="icon"><use href="#' + name + '"/></svg>'


def display(label):
    return label[:1].upper() + label[1:]


def term_markup(t, labels):
    key, kind, label = t["id"], t["kind"], t["label"]
    title = h(display(label) if label else key)
    values = [label, key, re.split(r"[/#]", t["legacy"])[-1], *t["alt"]]
    terms = (f'<a class="entry {kind}" href="#{key}" data-kind="{kind}" '
             f'data-filter="{h(" ".join(values))}" data-iri="{h(t["legacy"])}">{icon(kind)}{title}</a>')

    def ref(name):
        if name in labels:
            return f'<a href="#{labels[name]}">{h(name)}</a>'
        if name in EXTERNAL:
            return f'<a href="{h(EXTERNAL[name])}">{h(name)}</a>'
        return h(name)

    info = []
    def row(name, text):
        if text:
            info.append("<dt>" + name + "</dt><dd>" + text + "</dd>")

    row("Also called", h(", ".join(t["alt"])))
    row("Subclass of" if kind == "class" else "Subproperty of", ", ".join(map(ref, t["parent"])))
    row("Inverse", ref(t["inverse"]))
    row("Domain", ", ".join(map(ref, t["domain"])))
    row("Range", ", ".join(map(ref, t["range"])))
    row("Example", h(t["example"]))
    if not label:
        row("Label", "No label in this revision.")
    facts = "<dl>" + "".join(info) + "</dl>" if info else ""
    definition = h(t["definition"]) or "No definition is supplied in this revision of ARGO."
    article = f"""<article id="{key}" aria-labelledby="title-{key}">
  <div class="rowname"><span class="type {kind}">{icon(kind)}{KINDS[kind]}</span><code>{key}</code></div>
  <h3 id="title-{key}">{title}</h3>
  <p>{definition}</p>
  {facts}
  <div class="linkline"><code id="url-{key}">{BASE}{key}</code>
    <button type="button" class="copy js" data-source="url-{key}" aria-label="Copy identifier for {title}" title="Copy identifier">{icon('copy')}Copy</button>
  </div>
  <details><summary>Legacy identifier</summary><code>{h(t['legacy'])}</code></details>
</article>"""
    return terms, article


def validate_example(site, ids):
    text = (site / "socrates.ttl").read_text(encoding="utf-8")
    g = Graph().parse(data=text, format="turtle")
    argo, ex = Namespace(BASE), Namespace("https://example.org/")
    if not (set(g.objects(ex.argument, argo.ARG_00000017)) == {ex.p1, ex.p2}
            and set(g.objects(ex.argument, argo.ARG_00000021)) == {ex.c}
            and (ex.argument, RDF.type, argo.ARG_00000001) in g):
        raise ValueError("The example needs two premises and one conclusion.")
    for triple in g:
        for term in triple:
            if isinstance(term, URIRef) and term.startswith(BASE) and str(term)[len(BASE):] not in ids:
                raise ValueError("Unknown ARGO term in Socrates example.")
    return text.strip()


def render_page(root: Path, revision: str) -> str:
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Expected a full commit SHA")
    site = root / "site"
    assets = site / "assets"
    def data(name, mime):
        return "data:" + mime + ";base64," + base64.b64encode((assets / name).read_bytes()).decode("ascii")
    def read(name):
        return (site / name).read_text(encoding="utf-8")

    records = vocabulary(root)
    labels = {t["label"]: t["id"] for t in records if t["label"]}
    entries, articles = zip(*(term_markup(t, labels) for t in records))
    example = validate_example(site, {x["id"] for x in records})
    values = {
        "DISPLAYS": gallery(labels),
        "CSS": read("style.css") + "\n" + read("displays.css"),
        "SCRIPT": read("explore.js") + "\n" + read("displays.js"),
        "TERMS": "\n".join(entries), "ARTICLES": "\n".join(articles), "COUNT": str(len(records)),
        "EXAMPLE": h(example), "PORTRAIT": data("philosopher.webp", "image/webp"),
        "SERIF": data("newsreader.woff2", "font/woff2"), "ITALIC": data("newsreader-italic.woff2", "font/woff2"),
        "SANS": data("dmsans.woff2", "font/woff2"), "REPO": REPO, "SHA": revision,
        "GUIDE": f"{REPO}/blob/{revision}/docs/usage.md", "SHORT": revision[:12],
    }
    page = read("page.html")
    for name, value in values.items():
        page = page.replace("@@" + name + "@@", value)
    # The font distributions include their OFL notices, even in single-file exports.
    licenses = "\n".join(read("assets/" + k + "-license.txt") for k in ("dmsans", "newsreader"))
    page = page.replace("</head>", '<template id="font-licenses"><pre>' + h(licenses) + '</pre></template>\n</head>')
    if re.search(r"@@[A-Z]+@@", page):
        raise ValueError("Unresolved template field")
    return page
