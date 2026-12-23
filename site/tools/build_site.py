#!/usr/bin/env python3
"""Build, test or verify the ARGO project page and resolver. Never deploys."""

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent.parent
BASE = "https://ncor-network.org/argo/"
WHEELS = """rdflib==7.1.4 --hash=sha256:72f4adb1990fa5241abd22ddaf36d7cafa5d91d9ff2ba13f3086d339b213d997
pyparsing==3.2.3 --hash=sha256:a749938e02d6fd0b59b356ca504a24982314bb090c383e3cf201c95ef7e2bfcf
isodate==0.7.2 --hash=sha256:28009937d8031054830160fce6d409ed342816b543597cece116d966c6d99e15
"""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def dependencies(tmp):
    try:
        if version("rdflib").split(".")[0] == "7":
            return
    except PackageNotFoundError:
        pass
    print("Loading hash-checked RDFLib wheels into a temporary directory.", flush=True)
    lock = tmp / "requirements.txt"
    lock.write_text(WHEELS, encoding="ascii")
    target = tmp / "packages"
    subprocess.run([
        sys.executable, "-m", "pip", "--disable-pip-version-check", "install",
        "--quiet", "--no-cache-dir", "--no-deps", "--no-compile", "--no-input",
        "--only-binary=:all:", "--require-hashes", "--target", str(target), "-r", str(lock)
    ], check=True)
    sys.path.insert(0, str(target))


def checkout(clean):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    require(Path(git("rev-parse", "--show-toplevel")).resolve() == ROOT,
            "Run this script from a Git checkout of Argument-Ontology.")
    revision = git("rev-parse", "--verify", "HEAD")
    require(re.fullmatch("[a-f0-9]{40}", revision), "Unexpected Git commit ID.")
    if clean:
        require(not git("status", "--porcelain", "--untracked-files=all"),
                "Preparation and live verification need a clean checkout. Use --check for local edits.")
    return revision


def build(tmp, revision, page):
    from resolver import build_worker

    require(shutil.which("node"), "Node.js 18 or newer is required for local tests.")
    major = subprocess.check_output(["node", "-p", "process.versions.node.split('.')[0]"])
    require(int(major) >= 18, "Use Node.js 18 or newer.")
    worker = tmp / "worker.mjs"
    html = tmp / "index.html"
    worker.write_bytes(build_worker(ROOT, revision, page).encode("utf-8"))
    html.write_bytes(page.encode("utf-8"))
    subprocess.run(["node", str(TOOLS / "test_worker.mjs"), str(worker), str(ROOT),
                    revision, str(html)], check=True)
    return worker, html


def save(output, files, revision, prepare):
    output.mkdir(exist_ok=True, parents=True)
    contents = {path.name: path.read_bytes() for path in files}
    if prepare:
        digests = {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}
        manifest = {"revision": revision, "sha256": digests}
        contents["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    for name in contents:
        require(not (output / name).is_symlink(), "Refusing to overwrite a symlink at " + str(output / name))
    for name, data in contents.items():
        (output / name).write_bytes(data)
    print("Local files", output, flush=True)


def get(url, accept):
    # Do not follow term redirects. Check their targets without forwarding credentials.
    with TemporaryDirectory() as folder:
        body, headers = Path(folder) / "body", Path(folder) / "headers"
        status = int(subprocess.check_output([
            "curl", "-q", "-sS", "--compressed", "--proto", "=https",
            "--connect-timeout", "12", "--max-time", "40", "--retry", "1",
            "--header", "Accept: " + accept, "--user-agent", "NCOR-ARGO-site-check/1",
            "--output", str(body), "--dump-header", str(headers),
            "--write-out", "%{response_code}", url
        ]))
        raw = headers.read_text(encoding="iso-8859-1").strip().split("\n\n")[-1]
        fields = {key.strip().lower(): value.strip() for key, _, value in
                  (line.partition(":") for line in raw.splitlines()[1:])}
        return status, fields, body.read_bytes() if body.exists() else b""


class PageMarkers(HTMLParser):
    """Check document structure while allowing an edge-injected analytics tag."""

    def __init__(self):
        super().__init__()
        self.sections = set()
        self.figure = None
        self.figures = []
        self.diagrams = set()
        self.figure_links = set()
        self.articles = []
        self.entries = []
        self.links = set()
        self.iris = []
        self.code = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        key = values.get("id", "")
        if tag == "section":
            self.sections.add(key)
        if tag == "figure":
            self.figure = key
            self.figures.append(key)
        if tag == "svg" and self.figure and values.get("role") == "img":
            self.diagrams.add(self.figure)
        if tag == "article" and key.startswith("ARG_"):
            self.articles.append(key)
        if tag == "code" and key.startswith("url-ARG_"):
            self.code = key[4:]
        if tag == "a":
            href = values.get("href", "")
            self.links.add(href)
            if self.figure is None and href.startswith("#figure-"):
                self.figure_links.add(href[1:])
            if "entry" in values.get("class", "").split():
                self.entries.append(href)

    def handle_data(self, data):
        if self.code is not None:
            self.iris.append((self.code, data.strip()))

    def handle_endtag(self, tag):
        if tag == "figure":
            self.figure = None
        if tag == "code":
            self.code = None


def check_page(data, url, ids, revision, page):
    text = data.decode("utf-8")
    markers = PageMarkers()
    markers.feed(text)
    markers.close()
    require({"overview", "vocabulary", "example", "displays", "resources"} <= markers.sections,
            "Missing ARGO sections at " + url)
    figures = {f"figure-{i}" for i in range(1, 11)}
    require(sorted(markers.figures) == sorted(figures) and markers.diagrams == figures,
            "Missing or incorrect argument displays at " + url)
    require(figures <= markers.figure_links, "Incomplete argument display index at " + url)
    require(sorted(markers.articles) == sorted(ids), "Incorrect article anchors at " + url)
    require(all(href[1:] in ids for href in markers.links if href.startswith("#ARG_")),
            "Broken ARGO term link at " + url)
    require(sorted(markers.entries) == sorted("#" + key for key in ids),
            "Incorrect vocabulary links at " + url)
    require(all(BASE + name in markers.links for name in ["argo.ttl", "argo.rdf", "registry.csv"]),
            "Missing ontology downloads at " + url)
    require(any(href.endswith("/commit/" + revision) for href in markers.links),
            "Incorrect source revision link at " + url)
    require(sorted(markers.iris) == sorted((key, BASE + key) for key in ids),
            "Incorrect displayed term IRIs at " + url)
    for script in re.findall(r"<script\b[^>]*>(.*?)</script>", page, re.I | re.S):
        require(script in text, "Missing or changed inline JavaScript at " + url)


def verify(revision, page):
    from rdflib import Graph, URIRef
    from rdflib.compare import isomorphic
    from rdflib.namespace import OWL
    from resolver import build_worker

    require(shutil.which("curl"), "Install curl to check the live resolver.")
    # Validate the current source and HTML as in --check. No previous build is needed.
    build_worker(ROOT, revision, page)
    ttl = (ROOT / "Ontology/argo.ttl").read_bytes()
    registry = ROOT / "Identifiers/registry.csv"
    with registry.open(encoding="utf-8-sig", newline="") as stream:
        ids = [row["ncor_iri"][len(BASE):] for row in csv.DictReader(stream)]
    graph = Graph().parse(data=ttl, format="turtle", publicID=BASE)
    imports = set(graph.objects(URIRef(BASE), OWL.imports))
    require(imports == {
        URIRef("http://purl.obolibrary.org/obo/bfo/2020/bfo-core.ttl"),
        URIRef("https://www.commoncoreontologies.org/2026-08-13/EventOntology")
    }, "Unexpected BFO or CCO 2.2 imports in the source ontology.")

    def check(url, accept, status, mime=None, expected=None, location=None):
        code, fields, data = get(url, accept)
        detail = f"{url} (Accept {accept})"
        require(code == status, f"Expected HTTP {status} for {detail}, got {code}.")
        require(fields.get("x-argo-revision") == revision,
                f"Expected Worker revision {revision} at {detail}. Check the deployed code and routes.")
        if mime:
            require(fields.get("content-type", "").partition(";")[0].strip().lower() == mime,
                    "Incorrect Content-Type for " + detail)
        if expected is not None:
            require(data == expected, "Live bytes differ from the checkout at " + detail)
        if location:
            require(fields.get("location") == location, "Unexpected redirect target at " + detail)
        return data

    print("Checking the live ARGO resolver against", revision, flush=True)
    for url, accept in [(BASE, "text/html"), (BASE + "terms.html", "*/*")]:
        check_page(check(url, accept, 200, "text/html"), url, ids, revision, page)
    check(BASE[:-1], "*/*", 308, location=BASE)
    check(BASE, "*/*", 200, "text/turtle", ttl)
    check(BASE, "text/turtle", 200, "text/turtle", ttl)
    check(BASE + "argo.ttl", "*/*", 200, "text/turtle", ttl)
    check(BASE + "registry.csv", "*/*", 200, "text/csv", registry.read_bytes())
    xml_type = "application/rdf+xml"
    for url, accept in [(BASE, xml_type), (BASE + "argo.rdf", "*/*")]:
        xml = check(url, accept, 200, xml_type)
        require(b"<!DOCTYPE" not in xml.upper(), "Unexpected DOCTYPE at " + url)
        require(isomorphic(graph, Graph().parse(data=xml, publicID=BASE, format="xml")),
                "The live RDF/XML graph differs from the checked-out ontology at " + url)
    check(BASE + "unknown-identifier", "*/*", 404)
    check(BASE, "application/json", 406)

    def term(key):
        for accept, target in [("text/html", "terms.html#" + key), ("text/turtle", "argo.ttl"),
                               (xml_type, "argo.rdf")]:
            check(BASE + key, accept, 303, location=BASE + target)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(term, ids))
    print(f"PASS {len(ids)} live term IRIs, {3 * len(ids)} redirects, HTML, registry, Turtle,"
          " RDF/XML and BFO/CCO imports.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--check", action="store_true", help="test the working tree, including staged edits")
    modes.add_argument("--preview", type=Path, metavar="DIR", help="test and save index.html and worker.mjs")
    modes.add_argument("--prepare", action="store_true", help="test a clean commit and save files in Downloads")
    modes.add_argument("--verify", action="store_true", help="compare the live resolver to a clean checkout")
    parser.add_argument("--copy", action="store_true", help="copy the tested Worker with pbcopy during --prepare")
    opts = parser.parse_args()
    if opts.copy and not opts.prepare:
        parser.error("--copy only works with --prepare")
    require(sys.version_info >= (3, 9), "Use Python 3.9 or newer.")
    revision = checkout(opts.prepare or opts.verify)
    with TemporaryDirectory(prefix="argo-site-") as folder:
        tmp = Path(folder)
        dependencies(tmp)
        from render_page import render_page
        page = render_page(ROOT, revision)
        if opts.verify:
            verify(revision, page)
            return
        worker, html = build(tmp, revision, page)
        if opts.check:
            print("Working tree tested against HEAD", revision, flush=True)
            return
        if opts.preview:
            save(opts.preview.expanduser().resolve(), [worker, html], revision, False)
            return
        require(checkout(True) == revision, "HEAD changed during testing. Rerun --prepare.")
        output = Path.home() / "Downloads" / ("ARGO-Site-" + revision[:12])
        save(output, [worker, html], revision, True)
        if opts.copy:
            require(shutil.which("pbcopy"), "pbcopy is unavailable. Copy all of " + str(output / "worker.mjs"))
            subprocess.run(["pbcopy"], input=worker.read_bytes(), check=True)
            print("Worker code copied to the clipboard.")
        print("In Cloudflare, edit the existing ARGO Worker, replace all code with worker.mjs and deploy.")
        print("Keep the routes ncor-network.org/argo and ncor-network.org/argo/*.")
        print("No deployment or DNS change was made. After deployment, run python3 site/tools/build_site.py --verify.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit("Stopped. " + str(error))
