"""Validate owner-committed visibility requests; no visitor-supplied endpoint."""
import json
import math
import re

def sections(archive):
    number = 0
    for group, rows in archive.items():
        if not rows:
            continue
        count = math.ceil(len(rows) / 100)
        for i in range(count):
            number += 1
            yield group, number, rows[i * len(rows) // count : (i + 1) * len(rows) // count]

def read_selection(data, archive):
    root = data / "uye-duzenleme.json"
    config = json.loads(root.read_text(encoding="utf-8")) if root.is_file() else {}
    if not isinstance(config, dict):
        raise ValueError("Invalid archive editing settings")
    generation = config.get("generation")
    enabled = config.get("enabled") is True and type(generation) is int and generation > 0
    valid = {number: {row[0] for row in rows} for _, number, rows in sections(archive)}
    all_ids = set().union(*valid.values()) if valid else set()
    saved = config.get("hidden", [])
    if not isinstance(saved, list) or any(type(i) is not int or i not in all_ids for i in saved):
        raise ValueError("Invalid committed visibility list")
    hidden = set(saved)
    if enabled:
        for request in sorted((data / "uye-secimler").glob("*.json")):
            if not re.fullmatch(r"g\d{1,6}-a\d{2,4}-[0-9a-f]{12,40}\.json", request.name) or request.stat().st_size > 16384:
                continue
            try:
                body = json.loads(request.read_text(encoding="utf-8"))
            except (ValueError, UnicodeError):
                continue
            if not isinstance(body, dict) or set(body) != {"generation", "album", "hide"}:
                continue
            album, ids = body["album"], body["hide"]
            if type(body["generation"]) is not int or body["generation"] != generation or type(album) is not int or album not in valid:
                continue
            if not request.name.startswith(f"g{generation}-a{album:02d}-"):
                continue
            if not isinstance(ids, list) or not 1 <= len(ids) <= 100 or any(type(i) is not int or i not in valid[album] for i in ids):
                continue
            hidden.update(ids)
    return enabled, generation, hidden
