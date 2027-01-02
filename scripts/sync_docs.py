#!/usr/bin/env python3
"""Synchronise the three official documentation trees into this Mintlify site.

Sources (tracked files only, via ``git ls-files docs``):
  ../ddf-pipeline/docs  -> ddf-pipeline/, foundations/, glossary, reports/lotss-big
  ../DDFacet/docs       -> ddfacet/
  ../killMS/docs        -> killms/

Links are rewritten to site routes.  Images and downloadable files are copied
under images/ and files/.  The script never touches hand-written pages
(index.mdx, fr/, reports/... French page) nor any source repository.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent.parent
REPOS = {
    "ddf-pipeline": "ddf-pipeline",
    "DDFacet": "ddfacet",
    "killMS": "killms",
}
ROUTE_PREFIX = {
    "ddf-pipeline": "/ddf-pipeline",
    "DDFacet": "/ddfacet",
    "killMS": "/killms",
}
GITHUB_DOC_PREFIX = re.compile(
    r"https://github\.com/(?:mhardcastle|cyriltasse)/(?:ddf-pipeline|DDFacet|killMS)"
    r"/blob/HackathonRennes_June26_Adastra_CI/docs/([^)\s#]+)")
GITHUB_ROOT_README = (
    "https://github.com/mhardcastle/ddf-pipeline/blob/"
    "HackathonRennes_June26_Adastra_CI/README.md"
)
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".pdf")


def tracked_docs(repo_root: pathlib.Path):
    out = subprocess.check_output(
        ["git", "-C", str(repo_root), "ls-files", "docs"], text=True)
    return [line for line in out.splitlines() if line.strip()]


def dest_for(repo: str, rel: str):
    """Map a tracked docs path (docs/...) to (dest relative path, site URL)."""
    rel = rel[len("docs/"):]
    if repo == "ddf-pipeline":
        if rel == "README.md":
            return "ddf-pipeline/index.md", "/ddf-pipeline"
        if rel == "glossary.md":
            return "glossary.md", "/glossary"
        if rel == "runs.md":
            return "reports/lotss-big.md", "/reports/lotss-big"
        if rel.startswith("foundations/"):
            sub = rel[len("foundations/"):]
            if sub.startswith("files/"):
                f = sub[len("files/"):]
                return f"files/foundations/{f}", f"/files/foundations/{f}"
            if sub == "README.md":
                return "foundations/index.md", "/foundations"
            if sub.endswith(".md"):
                return f"foundations/{sub}", f"/foundations/{sub[:-3]}"
            return f"files/foundations/{sub}", f"/files/foundations/{sub}"
        if rel == "colname.txt":
            return "files/ddf-pipeline/colname.txt", "/files/ddf-pipeline/colname.txt"
        if rel == "streaming-ddf-pipeline-adastra.pdf":
            return ("files/ddf-pipeline/streaming-ddf-pipeline-adastra.pdf",
                    "/files/ddf-pipeline/streaming-ddf-pipeline-adastra.pdf")
        if rel.startswith("figures/"):
            return f"images/ddf-pipeline/{rel}", f"/images/ddf-pipeline/{rel}"
        if rel.endswith(".md"):
            if rel.endswith("/README.md"):
                route = rel[:-len("/README.md")]
                return f"ddf-pipeline/{route}/index.md", f"/ddf-pipeline/{route}"
            if rel == "how-to/develop/contribute.md":
                # Mintlify excludes pages whose basename is "contribute".
                route = "how-to/develop/contribute-a-change.md"
                return f"ddf-pipeline/{route}", f"/ddf-pipeline/{route[:-3]}"
            return f"ddf-pipeline/{rel}", f"/ddf-pipeline/{rel[:-3]}"
    elif repo == "DDFacet":
        if rel == "README.md":
            return "ddfacet/index.md", "/ddfacet"
        if rel.startswith("images/"):
            return f"images/ddfacet/{rel}", f"/images/ddfacet/{rel}"
        if rel.endswith(".md"):
            if rel.endswith("/README.md"):
                route = rel[:-len("/README.md")]
                return f"ddfacet/{route}/index.md", f"/ddfacet/{route}"
            if rel == "how-to/develop/contribute.md":
                # Mintlify excludes pages whose basename is "contribute".
                route = "how-to/develop/contribute-to-ddfacet.md"
                return f"ddfacet/{route}", f"/ddfacet/{route[:-3]}"
            return f"ddfacet/{rel}", f"/ddfacet/{rel[:-3]}"
    elif repo == "killMS":
        if rel == "README.md":
            return "killms/index.md", "/killms"
        if rel.startswith("images/"):
            return f"images/killms/{rel}", f"/images/killms/{rel}"
        if rel.endswith(".md"):
            if rel.endswith("/README.md"):
                route = rel[:-len("/README.md")]
                return f"killms/{route}/index.md", f"/killms/{route}"
            return f"killms/{rel}", f"/killms/{rel[:-3]}"
    # Fallback: downloadable file
    return f"files/{REPOS[repo]}/{rel}", f"/files/{REPOS[repo]}/{rel}"


def site_url_for_target(repo: str, docs_rel: str, anchor: str):
    """Return a site URL for a target docs-relative path inside ``repo``."""
    if docs_rel == "README.md" and repo == "ddf-pipeline":
        return "/" + (f"#{anchor}" if anchor else "")
    if docs_rel == "":
        return ROUTE_PREFIX[repo] + (f"#{anchor}" if anchor else "")
    if docs_rel.endswith("/"):
        if docs_rel == "figures/" and repo == "ddf-pipeline":
            return "/reports/lotss-big" + (f"#{anchor}" if anchor else "")
        docs_rel = docs_rel.rstrip("/") + "/README.md"
        return site_url_for_target(repo, docs_rel, anchor)
    target_docs = "docs/" + docs_rel
    # Find the matching tracked file (handles README/index normalization).
    try:
        _, url = dest_for(repo, target_docs)
    except Exception:
        return None
    if docs_rel == "README.md" and repo == "ddf-pipeline":
        url = "/"
    return url + (f"#{anchor}" if anchor else "")


def map_relative(repo: str, src_rel_docs: str, target: str):
    anchor = ""
    if "#" in target:
        target, anchor = target.split("#", 1)
    # Resolve relative to the source file's directory inside docs/.
    base_dir = pathlib.PurePosixPath(src_rel_docs).parent
    joined = pathlib.PurePosixPath(base_dir, target)
    parts = []
    escaped = False
    for part in joined.parts:
        if part == ".":
            continue
        if part == "..":
            if parts:
                parts.pop()
            else:
                escaped = True
                break
        else:
            parts.append(part)
    if escaped:
        # A link out of docs/ points at a repository file (README, VERSIONS, ...).
        import posixpath
        norm = posixpath.normpath(
            str(pathlib.PurePosixPath("docs", src_rel_docs).parent.joinpath(target)))
        repo_rel = norm.lstrip("/")
        owner_repo = {"ddf-pipeline": "mhardcastle/ddf-pipeline",
                      "DDFacet": "cyriltasse/DDFacet",
                      "killMS": "cyriltasse/killMS"}[repo]
        return (f"https://github.com/{owner_repo}/blob/HackathonRennes_June26_Adastra_CI/"
                f"{repo_rel}" + (f"#{anchor}" if anchor else ""))
    docs_rel = "/".join(parts)
    if docs_rel.endswith(".md") or docs_rel.endswith("/") or docs_rel in (
            "colname.txt", "streaming-ddf-pipeline-adastra.pdf", "figures"):
        if docs_rel == "figures" and repo == "ddf-pipeline":
            return "/reports/lotss-big" + (f"#{anchor}" if anchor else "")
        url = site_url_for_target(repo, docs_rel, anchor)
        return url
    if docs_rel.startswith("figures/") and repo == "ddf-pipeline":
        return f"/images/ddf-pipeline/{docs_rel}" + (f"#{anchor}" if anchor else "")
    if docs_rel.startswith("foundations/files/"):
        rest = docs_rel[len("foundations/files/"):]
        return f"/files/foundations/{rest}" + (f"#{anchor}" if anchor else "")
    if docs_rel.startswith("images/"):
        prefix = {"ddf-pipeline": "ddf-pipeline", "DDFacet": "ddfacet", "killMS": "killms"}[repo]
        return f"/images/{prefix}/{docs_rel}" + (f"#{anchor}" if anchor else "")
    # Any other tracked file (pdf, txt, ...).
    prefix = {"ddf-pipeline": "ddf-pipeline", "DDFacet": "ddfacet", "killMS": "killms"}[repo]
    return f"/files/{prefix}/{docs_rel}" + (f"#{anchor}" if anchor else "")


def rewrite_target(repo: str, src_rel_docs: str, target: str):
    raw = target.strip()
    if not raw or raw.startswith(("#", "mailto:", "/")):
        return target
    token = raw.split()[0].strip("<>")
    trailing = target[target.find(token) + len(token):] if token in target else ""
    # Official GitHub docs links.
    m = GITHUB_DOC_PREFIX.match(token)
    if m:
        repo_key = "ddf-pipeline" if "mhardcastle" in token else (
            "DDFacet" if "/DDFacet/" in token else "killMS")
        # root README special case
        rest = token.split("/docs/", 1)[1]
        anchor = ""
        if "#" in rest:
            rest, anchor = rest.split("#", 1)
        url = site_url_for_target(repo_key, rest, anchor)
        if url is not None:
            return url
    if token.startswith(GITHUB_ROOT_README):
        return "/ddf-pipeline"
    if token.startswith(("http://", "https://", "mailto:", "#")):
        return target
    mapped = map_relative(repo, src_rel_docs, token)
    return mapped if mapped is not None else target


AUTOLINK_RE = re.compile(r"<((?:https?://|mailto:)[^>\s]+)>")
FENCE_SPLIT_RE = re.compile(r"(```.*?```|~~~.*?~~~)", re.S)
INLINE_SPLIT_RE = re.compile(r"(`[^`\n]+`)")
AUTOLINK_LABELS = {
    "/ddfacet": "DDFacet documentation",
    "/killms": "killMS documentation",
    "/ddf-pipeline": "ddf-pipeline documentation",
    "/foundations": "foundations",
    "/glossary": "glossary",
}


def rewrite_prose(repo: str, src_rel_docs: str, part: str):
    """Rewrite autolinks and escape MDX-unsafe '<' outside inline code."""
    def auto(match):
        token = match.group(1)
        new = rewrite_target(repo, src_rel_docs, token)
        if not new:
            new = token
        if new != token and new in AUTOLINK_LABELS:
            return f"[{AUTOLINK_LABELS[new]}]({new})"
        return f"[{token}]({new})"

    subparts = INLINE_SPLIT_RE.split(part)
    for index in range(0, len(subparts), 2):
        chunk = AUTOLINK_RE.sub(auto, subparts[index])
        # Escape bare '<' left in prose (comparisons, placeholders, ...).
        chunk = chunk.replace("<", "&lt;")
        subparts[index] = chunk
    return "".join(subparts)


def rewrite_links(repo: str, src_rel_docs: str, text: str):
    """Rewrite links and make the result safe for Mintlify's MDX parser.

    MDX does not accept CommonMark autolinks (<https://...>) or a bare ``<``
    outside code, unlike GitHub-flavoured Markdown.  Markdown code spans and
    fences are left untouched.
    """
    fenced = FENCE_SPLIT_RE.split(text)
    for index in range(0, len(fenced), 2):
        part = fenced[index]

        # Markdown inline links and images (labels may contain code spans).
        def repl(match):
            prefix, target, suffix = match.group(1), match.group(2), match.group(3)
            new = rewrite_target(repo, src_rel_docs, target)
            return prefix + new + suffix

        part = re.sub(r"(!?\[[^\]]*\]\()([^)\s]+)([^)]*\))", repl, part)
        fenced[index] = rewrite_prose(repo, src_rel_docs, part)
    return "".join(fenced)


def add_frontmatter(path: pathlib.Path, text: str):
    """Convert a leading H1 to YAML frontmatter title."""
    lines = text.splitlines()
    title = None
    cut = None
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            cut = i
        break
    if title is None:
        title = path.stem.replace("-", " ").title()
    else:
        lines = lines[:cut] + lines[cut + 1:]
        # Drop a following blank line if present
        if cut < len(lines) and not lines[cut].strip():
            lines = lines[:cut] + lines[cut + 1:]
    fm = "---\ntitle: " + json.dumps(title, ensure_ascii=False) + "\n---\n\n"
    return fm + "\n".join(lines).lstrip("\n") + "\n"


def finalize_report(path: pathlib.Path):
    text = path.read_text()
    replacements = {
        "### Input — Données": "### Input — Dataset",
        "### Input — Configuration applicative": "### Input — Application configuration",
        "#### Output — Taille du répertoire de données": "#### Output — Run-directory size",
        "#### Output — Profil mémoire et I/O": "#### Output — Memory and I/O profile",
        "### Output — Taille du répertoire de données": "### Output — Run-directory size",
        "### Output — Profil mémoire et I/O": "### Output — Memory and I/O profile",
        "| Poste | Taille | Détail |": "| Item | Size | Detail |",
        "Comparaison inter-sites — ": "Cross-site comparison — ",
        "Comparaison 6×1 vs 6×2 (LoTSS big)": "Comparison 6×1 vs 6×2 (LoTSS big)",
        "Montée en charge Jean Zay (1 rang/nœud)": "Jean Zay scaling up (1 rank/node)",
        "Montée en charge Adastra (1 rang/nœud)": "Adastra scaling up (1 rank/node)",
        "1 nœud × 1 rang": "1 node × 1 rank",
        "3 nœuds × 1 rang": "3 nodes × 1 rank",
        "6 nœuds × 1 rang": "6 nodes × 1 rank",
        "6 nœuds × 2 rangs": "6 nodes × 2 ranks",
        "12 nœuds × 1 rang": "12 nodes × 1 rank",
        "24 nœuds × 1 rang": "24 nodes × 1 rank",
        "Deux rangs par nœud ne sont pas retenus sur Jean Zay : les deux rangs dépassent la capacité de mémoire partagée du nœud et DDFacet s'arrête sur `SIGBUS`.":
            "Two ranks per node are not retained on Jean Zay: the two ranks exceed the node shared-memory capacity and DDFacet terminates with `SIGBUS`.",
        "MS après run": "MS after run",
        "Cache DDFacet": "DDFacet cache",
        "Images FITS intermédiaires": "Intermediate FITS images",
        "Images restaurées finales": "Final restored images",
        "Solutions `.npz`": "Solutions `.npz`",
        "CSV monitoring": "Monitoring CSVs",
        "Autres": "Other",
        "24 répertoires `.ms` (133 GiB à l'extraction ; colonnes/solutions ajoutées par le pipeline)":
            "24 `.ms` directories (133 GiB at extraction; columns/solutions added by the pipeline)",
        "24 répertoires `.ms`": "24 `.ms` directories",
        "6 répertoires `big-mslist.txt.rank_*.ddfcache`":
            "6 `big-mslist.txt.rank_*.ddfcache` directories",
        "26 répertoires `*.ddfcache`": "26 `*.ddfcache` directories",
        "51 répertoires `*.ddfcache`": "51 `*.ddfcache` directories",
        "60 répertoires `*.ddfcache`": "60 `*.ddfcache` directories",
        "54 répertoires `*.ddfcache`": "54 `*.ddfcache` directories",
        "72 répertoires `*.ddfcache`": "72 `*.ddfcache` directories",
        "solutions et produits de calibration": "solutions and calibration products",
        "339 fichiers `*.fits` hors images restaurées finales":
            "339 `*.fits` files other than the final restored images",
        "2 fichiers (392 MiB chacun)": "2 files (392 MiB each)",
        "18 fichiers : 6 `DDF_monitor`, 6 `DDF_io_monitor`, 6 `DDF_register`":
            "18 files: 6 `DDF_monitor`, 6 `DDF_io_monitor`, 6 `DDF_register`",
        "24 fichiers : 6 `DDF_monitor`, 6 `DDF_io_monitor`, 12 `DDF_register`":
            "24 files: 6 `DDF_monitor`, 6 `DDF_io_monitor`, 12 `DDF_register`",
        "36 fichiers : 12 `DDF_monitor`, 12 `DDF_io_monitor`, 12 `DDF_register`":
            "36 files: 12 `DDF_monitor`, 12 `DDF_io_monitor`, 12 `DDF_register`",
        "9 fichiers : 3 `DDF_monitor`, 3 `DDF_io_monitor`, 3 `DDF_register`":
            "9 files: 3 `DDF_monitor`, 3 `DDF_io_monitor`, 3 `DDF_register`",
        "72 fichiers : 24 `DDF_monitor`, 24 `DDF_io_monitor`, 24 `DDF_register`":
            "72 files: 24 `DDF_monitor`, 24 `DDF_io_monitor`, 24 `DDF_register`",
        "6 fichiers : 2 `DDF_monitor`, 2 `DDF_io_monitor`, 2 `DDF_register`":
            "6 files: 2 `DDF_monitor`, 2 `DDF_io_monitor`, 2 `DDF_register`",
        "DicoModel, parset, fichiers de contrôle": "DicoModel, parset, control files",
        "Pic mémoire surveillé par nœud : **169,4–189,9 GiB** (moyenne 180,4 GiB), sur\n"
        "`DDF_monitor` ; les CSV bruts restent dans le répertoire de run.":
            "Monitored memory peak per node: **169.4–189.9 GiB** (mean 180.4 GiB), "
            "from `DDF_monitor`; the raw CSVs stay in the run directory.",
        "Monitoring CPU, mémoire et I/O du run LoTSS 24 nœuds sur Jean Zay":
            "CPU, memory and I/O monitoring of the LoTSS 24-node run on Jean Zay",
        "Monitoring CPU, mémoire et I/O du run LoTSS 12 nœuds sur Jean Zay":
            "CPU, memory and I/O monitoring of the LoTSS 12-node run on Jean Zay",
        "Monitoring CPU, mémoire et I/O du run LoTSS 3 nœuds sur Jean Zay":
            "CPU, memory and I/O monitoring of the LoTSS 3-node run on Jean Zay",
        "Monitoring CPU, mémoire et I/O du run LoTSS 6 nœuds sur Jean Zay":
            "CPU, memory and I/O monitoring of the LoTSS 6-node run on Jean Zay",
        "Monitoring CPU, mémoire et I/O du run LoTSS 6 nœuds":
            "CPU, memory and I/O monitoring of the LoTSS 6-node run",
        "Monitoring CPU, mémoire et I/O du run LoTSS 6 nodes × 2 ranks":
            "CPU, memory and I/O monitoring of the LoTSS 6-node × 2-rank run",
        "Version française :": "French version:",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    for nn in ("node2", "node23"):
        text = text.replace(
            "Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de\n"
            f"monitoring (hôtes remplacés par `node0`…`{nn}` ; les CSV bruts restent dans le\n"
            "répertoire de run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 %\n"
            "des autres), mémoire par nœud et I/O agrégé.",
            "Generated with `MemMonitor.py --Mode PlotOnce:3` from an anonymised copy of the\n"
            f"monitoring CSVs (hosts replaced by `node0`…`{nn}`; raw CSVs stay in the run\n"
            "directory). Top to bottom: CPU per node (rank 0, median and 10–90% band of the\n"
            "others), memory per node and aggregate I/O."
        )
    text = text.replace(
        "Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de\n"
        "monitoring (hôtes remplacés par `node0`…`node11` ; les CSV bruts restent dans le\n"
        "répertoire de run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 %\n"
        "des autres), mémoire par nœud et I/O agrégé.",
        "Generated with `MemMonitor.py --Mode PlotOnce:3` from an anonymised copy of the\n"
        "monitoring CSVs (hosts replaced by `node0`…`node11`; raw CSVs stay in the run\n"
        "directory). Top to bottom: CPU per node (rank 0, median and 10–90% band of the\n"
        "others), memory per node and aggregate I/O."
    )
    text = text.replace(
        "Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de\n"
        "monitoring (hôtes remplacés par `node0`…`node5` ; les CSV bruts restent dans le\n"
        "répertoire de run). De haut en bas : CPU par nœud (rang 0, médiane et bande 10–90 %\n"
        "des autres), mémoire par nœud et I/O agrégé.",
        "Generated with `MemMonitor.py --Mode PlotOnce:3` from an anonymised copy of the\n"
        "monitoring CSVs (hosts replaced by `node0`…`node5`; raw CSVs stay in the run\n"
        "directory). Top to bottom: CPU per node (rank 0, median and 10–90% band of the\n"
        "others), memory per node and aggregate I/O."
    )
    text = text.replace(
        "Généré par `MemMonitor.py --Mode PlotOnce:3` depuis une copie anonymisée des CSV de\n"
        "monitoring (hôtes remplacés par `node0`…`node5`).",
        "Generated with `MemMonitor.py --Mode PlotOnce:3` from an anonymised copy of the\n"
        "monitoring CSVs (hosts replaced by `node0`…`node5`)."
    )
    charts = [
        (
            "### Cross-site comparison — 6 nodes × 1 rank\n",
            "\n![Elapsed time, peak memory per rank, CPU efficiency and energy for "
            "Adastra and Jean Zay at 6 nodes × 1 rank]"
            "(/images/reports/lotss-6nodes-sites-comparison.svg)\n",
        ),
        (
            "### Comparison 6×1 vs 6×2 (LoTSS big)\n",
            "\n![Elapsed time, peak memory per rank, CPU efficiency and energy for the "
            "two validated 6-node runs](/images/reports/lotss-6nodes-comparison.svg)\n",
        ),
        (
            "### Jean Zay scaling up (1 rank/node)\n",
            "\n![Elapsed time, CPU efficiency, average cores and energy for the "
            "validated Jean Zay one-rank-per-node runs]"
            "(/images/reports/lotss-jean-zay-scaling.svg)\n",
        ),
        (
            "### Adastra scaling up (1 rank/node)\n",
            "\n![Elapsed time, CPU efficiency, average cores and energy for the "
            "validated Adastra one-rank-per-node runs]"
            "(/images/reports/lotss-adastra-scaling.svg)\n",
        ),
    ]
    for marker, chart in charts:
        if marker in text and chart.strip() not in text:
            text = text.replace(marker, marker + chart, 1)
    note = "\n\n*French version: [LoTSS big run report](/fr/reports/lotss-big).*\n"
    if "/fr/reports/lotss-big" not in text:
        text = text.rstrip() + note
    path.write_text(text)


def sync(repos_root: pathlib.Path, out_root: pathlib.Path):
    # Rebuild generated trees only; hand-written pages and showcase assets stay.
    for name in ("ddf-pipeline", "ddfacet", "killms", "foundations"):
        target = out_root / name
        if target.exists():
            shutil.rmtree(target)
    for name in ("glossary.md", "reports/lotss-big.md"):
        target = out_root / name
        if target.exists():
            target.unlink()
    for rel in ("files", "images/ddf-pipeline", "images/ddfacet", "images/killms"):
        target = out_root / rel
        if target.exists():
            shutil.rmtree(target)
    copied_pages = []
    copied_assets = []
    for repo in ("ddf-pipeline", "DDFacet", "killMS"):
        repo_root = repos_root / repo
        for rel in tracked_docs(repo_root):
            src = repo_root / rel
            if not src.is_file():
                continue
            dest_rel, _ = dest_for(repo, rel)
            if dest_rel.startswith("reports/") and dest_rel != "reports/lotss-big.md":
                continue
            if src.suffix.lower() == ".md":
                # skip local-only pages should they ever be tracked
                if rel in ("docs/index.md", "docs/testing.md", "docs/references.md"):
                    continue
                text = src.read_text(errors="ignore")
                text = rewrite_links(repo, rel[len("docs/"):], text)
                text = add_frontmatter(pathlib.Path(dest_rel), text)
                dest = out_root / dest_rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(text)
                copied_pages.append(dest_rel)
            else:
                dest = out_root / dest_rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                copied_assets.append(dest_rel)
    (out_root / "reports/lotss-big.md").parent.mkdir(parents=True, exist_ok=True)
    if (out_root / "reports/lotss-big.md").exists() or any(
            p == "reports/lotss-big.md" for p in copied_pages):
        finalize_report(out_root / "reports/lotss-big.md")
    return copied_pages, copied_assets


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repos-root", type=pathlib.Path,
                    default=BASE.parent)
    ap.add_argument("--out", type=pathlib.Path, default=BASE)
    args = ap.parse_args()
    pages, assets = sync(args.repos_root.resolve(), args.out.resolve())
    print(f"Synced {len(pages)} Markdown pages and {len(assets)} assets.")
    print("Pages:")
    for page in sorted(pages):
        print(" ", page)
    print("Assets:")
    for asset in sorted(assets):
        print(" ", asset)


if __name__ == "__main__":
    main()
