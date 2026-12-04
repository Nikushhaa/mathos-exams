"""Every UI module must parse (catches a stray bracket before the UI tests time out)."""

import shutil
import subprocess

import pytest

from conftest import ROOT

NODE = shutil.which("node")
FILES = sorted((ROOT / "ui" / "js").rglob("*.js"))


@pytest.mark.skipif(NODE is None, reason="node not installed")
@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_js_parses(path, tmp_path):
    copy = tmp_path / (path.stem + ".mjs")          # .mjs → parsed as an ES module
    copy.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([NODE, "--check", str(copy)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
