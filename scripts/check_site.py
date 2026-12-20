#!/usr/bin/env python3
"""Validate links, assets and Mintlify navigation for the ddf-website site."""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


GENERATED = {"/llms.txt", "/llms-full.txt", "/skill.md", "/mcp"}


def route_exists(url: str) -> bool:
    if url in GENERATED:
        return True
    s = url.split("#")[0].lstrip("/")
    if not s:
        return True
    if (ROOT / s).exists():
        return True
    for ext in (".md", ".mdx"):
        if (ROOT / (s + ext)).exists():
            return True
    for ext in (".md", ".mdx"):
        if (ROOT / s / ("index" + ext)).exists():
            return True
    return False


def check_links():
    errors = []
    files = list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.mdx"))
    for path in files:
        if path.name == "README.md" and path.parent == ROOT:
            continue
        text = re.sub(r"```.*?```", "", path.read_text(errors="ignore"), flags=re.S)
        for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", text):
            target = match.group(1).strip().split()[0].strip("<>")
            if not target or target.startswith(("#", "mailto:", "http://", "https://")):
                continue
            if target.startswith("/"):
                ok = route_exists(target)
            else:
                local = (path.parent / target.split("#")[0]).resolve()
                ok = local.exists() or (path.parent / (target.split("#")[0] + ".md")).exists()
            if not ok:
                errors.append(f"{path.relative_to(ROOT)}: {target}")
        for match in re.finditer(r'"(/images/[^"]+|/files/[^"]+)"', text):
            if not (ROOT / match.group(1).lstrip("/")).exists():
                errors.append(f"{path.relative_to(ROOT)}: missing asset {match.group(1)}")
    return errors


def nav_pages(node, out):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "pages" and isinstance(value, list):
                out.extend(value)
            else:
                nav_pages(value, out)
    elif isinstance(node, list):
        for item in node:
            nav_pages(item, out)


def main():
    errors = []
    docs = json.loads((ROOT / "docs.json").read_text())
    pages = []
    nav_pages(docs["navigation"], pages)
    pages = [re.sub(r"/index$", "", str(p)).replace("index", "", 1) if p == "index"
             else re.sub(r"/index$", "", str(p)) for p in pages]
    # Normalize page identifiers ending in /index.
    pages = ["index" if p == "" else p for p in pages]
    errors += [f"docs.json: route not found: {page}" for page in pages if not route_exists("/" + page)]
    all_pages = []
    for path in list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.mdx")):
        if path.name in ("README.md", "skill.md") and path.parent == ROOT:
            continue
        if path.parts[0] in ("scripts",):
            continue
        rel = path.relative_to(ROOT).as_posix()
        rel = re.sub(r"\.(md|mdx)$", "", rel)
        if rel.endswith("/index") or rel == "index":
            rel = rel[:-len("/index")] if rel.endswith("/index") else "index"
        all_pages.append(rel)
    missing_nav = sorted(p for p in all_pages if p not in pages and not p.startswith("fr/"))
    missing_nav = [p for p in missing_nav if p != "fr"]
    errors += [f"page not in navigation: {p}" for p in missing_nav]
    missing = check_links()
    errors += missing
    if errors:
        print("FAIL")
        for error in errors:
            print(" ", error)
        return 1
    print(f"OK: {len(pages)} navigation entries, {len(all_pages)} pages, links and assets resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
