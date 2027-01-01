#!/usr/bin/env python3
"""Generate the Jean Zay and Adastra scaling figures used in the LoTSS big report."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = "Outfit, Helvetica, Arial, sans-serif"

# Validated LoTSS big runs, one MPI rank per node and 40/192 threads per rank.
# Add the 3-node Jean Zay point here when job 350208 completes.
SITES = {
    "jean-zay": {
        "out": ROOT / "images/reports/lotss-jean-zay-scaling.svg",
        "title": "Jean Zay LoTSS big — scaling up with 1 rank per node",
        "subtitle": "24 Measurement Sets, 121–166 MHz, 40 threads per rank; "
                    "each point is a fresh validated run",
        "desc": "LoTSS L234026, 24 MS, one MPI rank per node on Jean Zay: "
                "validated runs at 3, 6, 12 and 24 nodes.",
        "runs": {
            3: {"elapsed_h": 25.973611, "cpu_eff": 59.92, "avg_cores": 71.91, "energy_mj": 63.09},
            6: {"elapsed_h": 14.723333, "cpu_eff": 53.31, "avg_cores": 127.94, "energy_mj": 70.60},
            12: {"elapsed_h": 8.988056, "cpu_eff": 43.38, "avg_cores": 208.24, "energy_mj": 79.68},
            24: {"elapsed_h": 6.094444, "cpu_eff": 31.64, "avg_cores": 303.74, "energy_mj": 95.60},
        },
    },
    "adastra": {
        "out": ROOT / "images/reports/lotss-adastra-scaling.svg",
        "title": "Adastra LoTSS big — scaling up with 1 rank per node",
        "subtitle": "24 Measurement Sets, 121–166 MHz, 192 threads per rank; "
                    "only validated LoTSS big measurements are shown",
        "desc": "LoTSS L234026, 24 MS, one MPI rank per node on Adastra GENOA: "
                "validated runs at 6 and 12 nodes.",
        "runs": {
            6: {"elapsed_h": 7.643333, "cpu_eff": 21.27, "avg_cores": 245.1, "energy_mj": 66.90},
            12: {"elapsed_h": 5.013611, "cpu_eff": 16.25, "avg_cores": 374.31, "energy_mj": 82.12},
        },
    },
}

PANELS = [
    ("Elapsed time", "h", "elapsed_h", 30.0, lambda v: f"{v:.2f} h"),
    ("CPU efficiency", "%", "cpu_eff", 65.0, lambda v: f"{v:.2f} %"),
    ("Average cores used", "cores", "avg_cores", 320.0, lambda v: f"{v:.1f}"),
    ("Energy", "MJ", "energy_mj", 100.0, lambda v: f"{v:.2f} MJ"),
]

W, H = 960, 560
COLOR = "#4e6fa3"
AXIS = "#8b8a82"
GRID = "#dce2e8"
TEXT = "#1c1c1a"
MUTED = "#68675f"


def line_panel(x, y, w, h, spec, runs):
    title, unit, key, vmax, fmt = spec
    nodes = sorted(runs)
    x_min, x_max = max(0, nodes[0] - 1), nodes[-1] + 1
    left, right, top, bottom = 54, w - 18, 30, h - 34
    plot_w, plot_h = right - left, bottom - top

    def px(node):
        return left + (node - x_min) / (x_max - x_min) * plot_w

    def py(value):
        return bottom - value / vmax * plot_h

    out = [f'<g transform="translate({x},{y})">']
    out.append(
        f'<text x="0" y="18" font-family="{FONT}" font-size="15" font-weight="600" '
        f'fill="{TEXT}">{title}</text>'
    )
    out.append(
        f'<text x="{w}" y="18" text-anchor="end" font-family="{FONT}" font-size="11" '
        f'fill="{MUTED}">{unit}</text>'
    )
    for frac in (0, 0.25, 0.5, 0.75, 1.0):
        value = vmax * frac
        yy = py(value)
        out.append(
            f'<line x1="{left}" y1="{yy:.1f}" x2="{right}" y2="{yy:.1f}" '
            f'stroke="{GRID}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{left - 8}" y="{yy + 4:.1f}" text-anchor="end" '
            f'font-family="{FONT}" font-size="10" fill="{MUTED}">{value:g}</text>'
        )
    out.append(
        f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" '
        f'stroke="{AXIS}" stroke-width="1"/>'
    )
    for node in nodes:
        xx = px(node)
        out.append(
            f'<text x="{xx:.1f}" y="{bottom + 18}" text-anchor="middle" '
            f'font-family="{FONT}" font-size="11" fill="{MUTED}">{node}</text>'
        )
    points = " ".join(f"{px(n):.1f},{py(runs[n][key]):.1f}" for n in nodes)
    if len(nodes) > 1:
        out.append(
            f'<polyline points="{points}" fill="none" stroke="{COLOR}" '
            f'stroke-width="2.5" stroke-linejoin="round"/>'
        )
    for node in nodes:
        value = runs[node][key]
        xx, yy = px(node), py(value)
        out.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="5" fill="{COLOR}"/>')
        out.append(
            f'<text x="{xx:.1f}" y="{yy - 11:.1f}" text-anchor="middle" '
            f'font-family="{FONT}" font-size="11" font-weight="600" '
            f'fill="{TEXT}">{fmt(value)}</text>'
        )
    out.append(
        f'<text x="{left + plot_w / 2:.1f}" y="{h - 4}" text-anchor="middle" '
        f'font-family="{FONT}" font-size="10" fill="{MUTED}">nodes</text>'
    )
    out.append("</g>")
    return "\n".join(out)


def build(site):
    runs = site["runs"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        '<title id="title">Scaling up with one MPI rank per node</title>',
        f'<desc id="desc">{site["desc"]}</desc>',
        f'<rect width="{W}" height="{H}" rx="18" fill="#f7f9fa" stroke="#d8dee4"/>',
        f'<text x="32" y="42" font-family="{FONT}" font-size="19" font-weight="700" '
        f'fill="{TEXT}">{site["title"]}</text>',
        f'<text x="32" y="65" font-family="{FONT}" font-size="12" fill="{MUTED}">'
        f'{site["subtitle"]}</text>',
        line_panel(32, 88, 436, 208, PANELS[0], runs),
        line_panel(492, 88, 436, 208, PANELS[1], runs),
        line_panel(32, 314, 436, 208, PANELS[2], runs),
        line_panel(492, 314, 436, 208, PANELS[3], runs),
        f'<text x="32" y="545" font-family="{FONT}" font-size="11" fill="{MUTED}">'
        f'Source: docs/runs.md; metrics from sacct and scripts/perf_report.py. '
        f'Elapsed is job wall time; MaxRSS is not shown.</text>',
        "</svg>",
    ]
    site["out"].parent.mkdir(parents=True, exist_ok=True)
    site["out"].write_text("\n".join(parts) + "\n")
    print(site["out"])


def main():
    for site in SITES.values():
        build(site)


if __name__ == "__main__":
    main()
