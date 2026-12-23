"""Build NCOR's self-contained ARGO Worker from a checked-out ontology and HTML."""

import base64
import csv
import hashlib
import io
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


_ARGO_BASE = "https://ncor-network.org/argo/"
_ARGO_ID = re.compile(r"ARG_[0-9]{8}")
_ARGO_KINDS = ("Class", "ObjectProperty", "AnnotationProperty")


class _ArgoPage(HTMLParser):
    """Inspect the rendered HTML without reserializing it."""

    def __init__(self):
        super().__init__()
        self.anchors = Counter()
        self.hashes = set()
        self.script = None

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id" and value and _ARGO_ID.fullmatch(value):
                self.anchors[value] += 1
            if name.startswith("on") or (tag == "script" and name == "src"):
                raise ValueError("Use only embedded script blocks and addEventListener.")
        if tag == "script":
            self.script = []

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            source = "".join(self.script).encode("utf-8")
            digest = base64.b64encode(hashlib.sha256(source).digest()).decode("ascii")
            self.hashes.add("'sha256-" + digest + "'")
            self.script = None

    def policy(self, page, ids):
        # Browsers normalize CRLF and CR before hashing inline scripts for CSP.
        self.feed(page.replace("\r\n", "\n").replace("\r", "\n"))
        self.close()
        if self.script is not None:
            raise ValueError("Unclosed script in the rendered HTML.")
        if self.anchors != Counter(ids):
            bad = sorted((self.anchors - Counter(ids)) + (Counter(ids) - self.anchors))
            raise ValueError("Expected exactly one HTML anchor per term. Check " + ", ".join(bad))
        scripts = " ".join(sorted(self.hashes)) or "'none'"
        return (
            "default-src 'none'; script-src " + scripts + "; script-src-attr 'none'; "
            "style-src 'unsafe-inline'; font-src data:; img-src data:; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
        )


def _argo_representations(root):
    from rdflib import Graph, URIRef
    from rdflib.compare import isomorphic, to_canonical_graph
    from rdflib.namespace import OWL, RDF, RDFS

    # Preserve the original byte streams, including line endings and any CSV BOM.
    turtle = (root / "Ontology/argo.ttl").read_bytes()
    registry = (root / "Identifiers/registry.csv").read_bytes()
    reader = csv.DictReader(io.StringIO(registry.decode("utf-8-sig"), newline=""), strict=True)
    if sorted(reader.fieldnames or []) != ["kind", "label", "legacy_iri", "ncor_iri"]:
        raise ValueError("Unexpected ARGO registry columns.")
    rows = list(reader)
    ids, legacy = [], set()
    for row in rows:
        if None in row or None in row.values():
            raise ValueError("Incomplete or malformed registry row.")
        iri = row["ncor_iri"]
        key = iri[len(_ARGO_BASE):]
        if not iri.startswith(_ARGO_BASE) or not _ARGO_ID.fullmatch(key):
            raise ValueError("Invalid ARGO term IRI " + repr(iri))
        ids.append(key)
        legacy.add(row["legacy_iri"])
    if (len(ids) < 39 or len(set(ids)) != len(ids) or len(legacy) != len(ids)
            or "" in legacy):
        raise ValueError("Incomplete ARGO registry or duplicate IRI.")

    graph = Graph().parse(data=turtle, format="turtle", publicID=_ARGO_BASE)
    if set(graph.subjects(RDF.type, OWL.Ontology)) != {URIRef(_ARGO_BASE)}:
        raise ValueError("Expected a single ontology with the NCOR ARGO ontology IRI.")
    declared = {
        (str(term), kind) for kind in _ARGO_KINDS
        for term in graph.subjects(RDF.type, OWL[kind])
        if str(term).startswith(_ARGO_BASE)
    }
    if declared != {(row["ncor_iri"], row["kind"]) for row in rows}:
        raise ValueError("Term IRIs or kinds differ between Turtle and the registry.")
    for row in rows:
        iri = URIRef(row["ncor_iri"])
        labels = {str(label) for label in graph.objects(iri, RDFS.label)}
        if row["label"] not in (labels or {""}):
            raise ValueError("Registry label mismatch for " + str(iri))

    # RDFLib ordinarily varies blank node IDs and iteration order between builds.
    # Stable output lets independent builds of one revision compare file hashes.
    class OrderedGraph(Graph):
        def triples(self, pattern):
            yield from sorted(super().triples(pattern), key=lambda t: tuple(v.n3() for v in t))

    ordered = OrderedGraph()
    for triple in to_canonical_graph(graph):
        ordered.add(triple)
    for predicate in sorted(set(ordered.predicates())):
        ordered.namespace_manager.compute_qname_strict(predicate)
    xml = ordered.serialize(format="xml", encoding="utf-8")
    if not isomorphic(graph, Graph().parse(data=xml, format="xml", publicID=_ARGO_BASE)):
        raise ValueError("RDF/XML serialization changed the ontology graph.")
    return ids, turtle.decode("utf-8"), xml.decode("utf-8"), registry.decode("utf-8")


def build_worker(root: Path, revision: str, page: str) -> str:
    """Return one ES module for the ARGO checkout at the supplied commit SHA."""
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Use the full 40-character lowercase Git commit SHA.")
    ids, turtle, xml, registry = _argo_representations(Path(root))
    policy = _ArgoPage().policy(page, ids)
    # JSON literals prevent data from becoming JavaScript and preserve UTF-8 on output.
    return "\n".join([
        "// NCOR Network ARGO. Route only ncor-network.org/argo and ncor-network.org/argo/*.",
        "const revision = " + json.dumps(revision) + ";",
        "const terms = new Set(" + json.dumps(ids) + ");",
        "const turtle = " + json.dumps(turtle) + ";",
        "const xml = " + json.dumps(xml) + ";",
        "const page = " + json.dumps(page) + ";",
        "const CSV = " + json.dumps(registry) + ";",
        "const policy = " + json.dumps(policy) + ";",
        _ARGO_HANDLER,
    ])


_ARGO_HANDLER = r"""
const types = {html: 'text/html', ttl: 'text/turtle', rdf: 'application/rdf+xml', csv: 'text/csv'};
const variants = {'argo.ttl': 'ttl', 'argo.rdf': 'rdf', 'terms.html': 'html', 'registry.csv': 'csv'};
const docs = {html: page, ttl: turtle, rdf: xml, csv: CSV};

// Each representation takes its most specific quality. Prefer Turtle, then RDF/XML on ties.
function negotiate(header) {
  const ranges = (header || '*/*').toLowerCase().split(',').map(part => {
    const [type, ...params] = part.split(';').map(value => value.trim());
    const field = params.find(value => /^q\s*=/.test(value));
    const q = field ? Number(field.slice(field.indexOf('=') + 1)) : 1;
    return {type, q: q >= 0 && q <= 1 ? q : 0};
  });
  let selected = null, best = 0;
  for (const key of ['ttl', 'rdf', 'html']) {
    const mime = types[key], group = mime.split('/')[0] + '/*';
    const match = ranges.find(item => item.type === mime) ||
                  ranges.find(item => item.type === group) ||
                  ranges.find(item => item.type === '*/*');
    if (match && match.q > best) {
      best = match.q;
      selected = key;
    }
  }
  return selected;
}

export default {
  async fetch(request) {
    const url = new URL(request.url), path = url.pathname, method = request.method;
    const headers = {
      'Vary': 'Accept', 'Cache-Control': 'no-store',
      'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, HEAD, OPTIONS',
      'X-Content-Type-Options': 'nosniff', 'X-ARGO-Revision': revision,
      'Content-Security-Policy': policy
    };
    function reply(status, body, mime = 'text/plain', extra = {}) {
      return new Response(method === 'HEAD' || status === 204 ? null : body, {
        status, headers: {...headers, 'Content-Type': mime + '; charset=utf-8', ...extra}
      });
    }
    function redirect(target, status = 303) {
      const location = new URL(target, url.origin).href;
      return reply(status, 'See ' + location, 'text/plain', {Location: location});
    }
    if (method === 'OPTIONS') return reply(204, null);
    if (method !== 'GET' && method !== 'HEAD') {
      return reply(405, 'Method not allowed', 'text/plain', {Allow: 'GET, HEAD, OPTIONS'});
    }
    if (path === '/argo') return redirect('/argo/', 308);
    if (!path.startsWith('/argo/')) return reply(404, 'Unknown path');
    const id = path.slice(6);
    if (Object.prototype.hasOwnProperty.call(variants, id)) {
      const key = variants[id];
      return reply(200, docs[key], types[key]);
    }
    if (id && !terms.has(id)) return reply(404, 'Unknown ARGO identifier');
    const kind = negotiate(request.headers.get('Accept'));
    if (!kind) return reply(406, 'Available formats: text/turtle, application/rdf+xml, text/html');
    if (id) return redirect(kind === 'html' ? '/argo/terms.html#' + id : '/argo/argo.' + kind);
    return reply(200, docs[kind], types[kind]);
  }
};
"""
