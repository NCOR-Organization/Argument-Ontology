"""Run the ARGO checks against pinned CCO 2.2 modules with no Python dependencies."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://raw.githubusercontent.com/CommonCoreOntology/CommonCoreOntologies/v2.2/src/"
IMPORTS = ROOT / "Ontology/imports/cco-2.2"
ROBOT = ROOT / "Tests/.tools/robot-1.9.5.jar"
JAR_URL = "https://github.com/ontodev/robot/releases/download/v1.9.5/robot.jar"
JAR_SHA = "21e96a9f6ac90dacdb6fa1303ac9b49b0d2be3594ecacf4c0e3d0e68e86def57"
HASHES = {
    "EventOntology.ttl": "fa0063e0d0e2a95bcd32a5ddfe6c9661b540e91f2e4e45fd73c779cc282afed9",
    "InformationEntityOntology.ttl": "294f81969d05af6d941625e08636d7f1289a1e36908aae22ca48d6176417571b",
    "GeospatialOntology.ttl": "ab1208db13c8a3f718afa6b9bc8005b2c08a55829c705781f466722fe8a7809b",
    "TimeOntology.ttl": "e7153579558648934b5d1576bc986b8db4f2d250bbe41932d9802fad7ab2a92e",
    "ExtendedRelationOntology.ttl": "280026a63fb7ea85e8d8f03274bef2f5521d6a9208e17bc9117c1c4b9a660aea",
    "bfo-core.ttl": "128f5fe1dab7ee804a3037a836813e5953c846eeeefee883a47d5db0b37a106b",
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def obtain(path, url, expected, offline):
    if path.is_file():
        if digest(path) != expected:
            sys.exit("Unexpected checksum. Move the cached file aside and retry: " + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(path.parent)) as temp:
        part = Path(temp) / path.name
        if path == ROBOT and os.getenv("ROBOT_JAR"):
            shutil.copyfile(Path(os.environ["ROBOT_JAR"]).expanduser(), part)
        elif offline:
            sys.exit("Missing offline dependency: " + str(path))
        else:
            print("Fetching " + path.name, flush=True)
            subprocess.run(["curl", "-q", "-fsSL", "--retry", "3", "--connect-timeout", "20",
                            "--max-time", "360", "--proto", "=https", "--proto-redir", "=https",
                            "--output", str(part), url], check=True)
        if digest(part) != expected:
            sys.exit("Checksum mismatch for " + path.name)
        part.replace(path)


def java():
    candidates = [shutil.which("java")]
    if os.getenv("JAVA_HOME"):
        candidates.insert(0, str(Path(os.environ["JAVA_HOME"]) / "bin/java"))
    if sys.platform == "darwin":
        candidates = [p for p in candidates if p != "/usr/bin/java"]
        for root in ("/opt/homebrew/opt/", "/usr/local/opt/"):
            candidates.extend(root + pkg + "/bin/java" for pkg in ("openjdk@21", "openjdk@17", "openjdk"))
        for root in (Path("/Library"), Path.home() / "Library"):
            candidates.extend(map(str, root.glob("Java/JavaVirtualMachines/*/Contents/Home/bin/java")))
        candidates.append("/usr/bin/java")
    for exe in candidates:
        if not exe or not os.access(exe, os.X_OK):
            continue
        ver = subprocess.run([exe, "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        match = re.search(r'version "(\d+)', ver.stdout)
        if not ver.returncode and match and int(match[1]) >= 17:
            return exe
    sys.exit("A JDK 17 or newer is needed. On a Mac with Homebrew run brew install openjdk@21 and retry.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="use only previously verified downloads")
    parser.add_argument("--imports-only", action="store_true", help="prepare the XML catalog files without Java")
    opts = parser.parse_args()
    if not opts.imports_only:
        exe = java()
    for name, sha in HASHES.items():
        directory = "cco-imports/" if name == "bfo-core.ttl" else "cco-modules/"
        obtain(IMPORTS / name, BASE + directory + name, sha, opts.offline)
    print("Verified five CCO 2.2 modules and BFO.", flush=True)
    if opts.imports_only:
        return
    obtain(ROBOT, JAR_URL, JAR_SHA, opts.offline)
    print("Running Jena, OWLAPI and HermiT with ROBOT 1.9.5.", flush=True)
    subprocess.run([exe, "-Xmx2g", "-Dfile.encoding=UTF-8", "-cp", str(ROBOT),
                    "Tests/ArgoTest.java"], cwd=str(ROOT), check=True, timeout=300)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
