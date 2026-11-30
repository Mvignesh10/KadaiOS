from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


class EntryAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "src" in attrs:
            self.scripts.append(attrs["src"])
        if tag == "link" and "href" in attrs:
            self.links.append(attrs["href"])


def test_entry_and_expo_bundles_resolve_from_the_component_mount():
    entry = EntryAssets()
    entry.feed((FRONTEND / "index.html").read_text(encoding="utf-8"))
    assert urlsplit(entry.scripts[0]).path == "./bridge.js"
    assert any("/_expo/" in path for path in entry.scripts[1:])
    files = {file.relative_to(FRONTEND).as_posix() for file in FRONTEND.rglob("*") if file.is_file()}
    for target in entry.scripts + entry.links:
        assert target.startswith("./"), target
        assert unquote(urlsplit(target).path[2:]) in files, target

    references = set()
    for bundle in (FRONTEND / "_expo").rglob("*.js"):
        source = bundle.read_text(encoding="utf-8")
        assert "/component/kadaios_expo_component.kadaios" not in source, bundle.name
        for literal in re.findall(r'globalThis\.__kadaiosComponentBase \+ ("(?:[^"\\]|\\.)*")', source):
            path = json.loads(literal)
            if path.startswith(("/assets/", "/_expo/")):
                references.add(unquote(path[1:]))
    assert references <= files, sorted(references - files)
    assert any(path.endswith(".ttf") for path in references)
    assert any(path.endswith(".js") for path in references)
