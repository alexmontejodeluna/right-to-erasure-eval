"""The searches of the web page are a copy in JavaScript: they have to say the same as the ones in Python."""

import json
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

import pytest

from erasure.names import exact, identifiers, tolerant
from erasure.world import FIRST, LAST, build

PAGE = Path(__file__).resolve().parents[1] / "docs" / "page.js"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_page_finds_the_same(tmp_path):
    people, texts = build()
    cases = [(p, t.body) for p in people[:60] for t in texts[:200]]
    cases += [
        (p, x)
        for p in people[:60]
        for x in (f"{p.first} {p.last1[1:]}", p.phone.replace(" ", "-"), "x" + p.email, p.contract.lower(), f"{p.last1} {p.last2} {p.first}")
    ]
    (tmp_path / "cases.json").write_text(json.dumps([[asdict(p), x] for p, x in cases]), encoding="utf-8")
    code = (
        f"globalThis.D = {json.dumps({'first': FIRST, 'last': LAST})}; const c = require({str(PAGE)!r});"
        f"const x = JSON.parse(require('fs').readFileSync({str(tmp_path / 'cases.json')!r}, 'utf8'));"
        "console.log(JSON.stringify(x.map(([p, t]) => [c.exact(p, t), c.identifiers(p, t), c.tolerant(p, t)])))"
    )
    said = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)
    assert said == [[exact(p, x), identifiers(p, x), tolerant(p, x)] for p, x in cases]
