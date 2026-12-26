#!/usr/bin/env python3
"""Generate the Adastra vs Jean Zay 6-node comparison figure used in the report."""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "images/reports/lotss-6nodes-sites-comparison.svg"
FONT = "Outfit, Helvetica, Arial, sans-serif"
PANELS = [
    ("Elapsed time", "h", 7.643, 14.723, "7 h 38", "14 h 43", 16.5),
    ("Peak memory / rank", "GiB", 209.15, 112.61, "209.15", "112.61", 230.0),
    ("CPU efficiency", "%", 21.27, 53.31, "21.27 %", "53.31 %", 60.0),
    ("Energy", "MJ", 66.90, 70.60, "66.90", "70.60", 80.0),
]
W, H = 960, 520


def panel(x, y, w, h, spec):
    title, unit, a, b, la, lb, vmax = spec
    out = [f'<g transform="translate({x},{y})">']
    out.append(
        f'<text x="0" y="18" font-family="{FONT}" font-size="15" font-weight="600" '
        f'fill="#1c1c1a">{title}</text>'
    )
    out.append(
        f'<text x="{w}" y="18" text-anchor="end" font-family="{FONT}" font-size="11" '
        f'fill="#68675f">{unit}</text>'
    )
    plot_w = w - 160
    rows = [
        ("Adastra — 6×1", a, la, "#4e6fa3"),
        ("Jean Zay — 6×1", b, lb, "#7e5071"),
    ]
    for i, (label, value, text, color) in enumerate(rows):
        yy = 46 + i * 44
        out.append(
            f'<text x="0" y="{yy}" font-family="{FONT}" font-size="12" '
            f'fill="#5c5b56">{label}</text>'
        )
        out.append(
            f'<rect x="132" y="{yy - 13}" width="{plot_w}" height="16" rx="8" '
            f'fill="#e3e8ed"/>'
        )
        bw = max(4.0, plot_w * value / vmax)
        out.append(
            f'<rect x="132" y="{yy - 13}" width="{bw:.1f}" height="16" rx="8" '
            f'fill="{color}"/>'
        )
        out.append(
            f'<text x="{132 + bw + 8:.1f}" y="{yy}" font-family="{FONT}" '
            f'font-size="12" font-weight="600" fill="#1c1c1a">{text}</text>'
        )
    out.append("</g>")
    return "\n".join(out)


def main():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        '<title id="title">LoTSS big: Adastra vs Jean Zay at 6 nodes and one MPI rank per node</title>',
        '<desc id="desc">L234026 24 MS, one rank per node: Adastra 7.64 h, 209.15 GiB per rank, '
        '21.27 percent CPU efficiency, 66.90 MJ; Jean Zay 14.72 h, 112.61 GiB per rank, '
        '53.31 percent CPU efficiency, 70.60 MJ.</desc>',
        f'<rect width="{W}" height="{H}" rx="18" fill="#f7f9fa" stroke="#d8dee4"/>',
        f'<text x="32" y="42" font-family="{FONT}" font-size="19" font-weight="700" '
        f'fill="#1c1c1a">LoTSS L234026 — Adastra vs Jean Zay, 6 nodes × 1 rank</text>',
        f'<text x="32" y="65" font-family="{FONT}" font-size="12" fill="#68675f">'
        f'24 Measurement Sets, 121–166 MHz, fresh data copy; Adastra: 192 threads/rank; '
        f'Jean Zay: 40 threads/rank</text>',
        panel(32, 86, 436, 150, PANELS[0]),
        panel(492, 86, 436, 150, PANELS[1]),
        panel(32, 262, 436, 150, PANELS[2]),
        panel(492, 262, 436, 150, PANELS[3]),
        f'<text x="32" y="475" font-family="{FONT}" font-size="11" fill="#68675f">'
        f'Source: docs/runs.md; metrics from sacct and scripts/perf_report.py. '
        f'Elapsed is job wall time; memory is peak RSS per MPI rank.</text>',
        "</svg>",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
