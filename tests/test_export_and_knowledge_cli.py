"""Regression tests for slug collision safety in export and `awsprite knowledge` CLI."""

# isort: skip_file

from __future__ import annotations

import json

from awsprite import cli
from awsprite.client import SpriteClient
from awsprite.export import build_pack, fetch_all_knowledge


def test_build_pack_never_overwrites_on_numbered_slug_collision():
    state = {"id": "s1", "name": "Pip", "stage": "child", "form": "scholar", "knowledge_count": 3}
    entries = [
        {"id": "e1", "kind": "fact", "title": "Foo Bar", "content": "first"},
        {"id": "e2", "kind": "fact", "title": "Foo Bar", "content": "second"},
        {"id": "e3", "kind": "fact", "title": "Foo Bar 2", "content": "third"},
    ]
    files = build_pack(state, entries)
    fact_pages = {k: v for k, v in files.items() if k.startswith("knowledge/fact/")}
    assert len(fact_pages) == 3
    all_text = "\n".join(fact_pages.values())
    assert "first" in all_text and "second" in all_text and "third" in all_text


def test_fetch_all_knowledge_clamps_non_positive_page_size():
    calls = []

    def fake_knowledge(limit, offset):
        calls.append((limit, offset))
        return ([{"id": "e1", "title": "One"}], 1) if offset == 0 else ([], 1)

    rows = fetch_all_knowledge(fake_knowledge, page=0)
    assert len(rows) == 1
    assert calls[0] == (1, 0)


def test_cli_knowledge_lists_taught_entries(monkeypatch, capsys):
    def transport(method, url, body, headers, timeout):
        return 200, json.dumps({
            "count": 1,
            "entries": [{"id": "e1", "kind": "fact", "title": "The ocean", "content": "deep"}],
        }).encode()

    monkeypatch.setattr(
        cli, "_client_from_args", lambda args: SpriteClient("https://x", transport=transport)
    )
    assert cli.main(["--json", "knowledge"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["count"] == 1
    assert out["entries"][0]["title"] == "The ocean"
