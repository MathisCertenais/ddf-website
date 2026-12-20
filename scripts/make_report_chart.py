#!/usr/bin/env python3
"""Generate the LoTSS 6-node comparison figure used in the reports."""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "images/reports/lotss-6nodes-comparison.svg"
FONT = "Outfit, Helvetica, Arial, sans-serif"
PANELS = [
    ("Elapsed time", "h", 7.643, 5.212, "7 h 39", "5 h 12", 8.3),
    ("Peak memory / rank", "GiB", 209.15, 139.21, "209.15", "139.21", 230.0),
    ("CPU efficiency", "%", 21.27, 28.32, "21.27 %", "28.32 %", 31.0),
    ("Energy", "MJ", 66.90, 48.66, "66.90", "48.66", 73.0),
]
W, H = 960, 520


def panel(x, y, w, h, spec):
    title, unit, a, b, la, lb, vmax = spec
    out = [f'<g transform="translate({x},{y})">']
    out.append(f'<text x="0" y="18" font-family="{FONT}" font-size="15" font-weight="600" fill="#1c1c1a">{title}</text>')
    out.append(f'<text x="{w}" y="18" text-anchor="end" font-family="{FONT}" font-size="11" fill="#68675f">{unit}</text>')
    ax_y = 108
    plot_w = w - 160
    rows = [("6 nodes × 1 rank", a, la, "#4e6fa3"),
            ("6 nodes × 2 ranks", b, lb, "#7e5071")]
    for i, (label, value, text, color) in enumerate(rows):
        yy = 46 + i * 44
        out.append(f'<text x="0" y="{yy}" font-family="{FONT}" font-size="12" fill="#5c5b56">{label}</text>')
        out.append(f'<rect x="132" y="{yy-13}" width="{plot_w}" height="16" rx="8" fill="#e3e8ed"/>')
        bw = max(4.0, plot_w * value / vmax)
        out.append(f'<rect x="132" y="{yy-13}" width="{bw:.1f}" height="16" rx="8" fill="{color}"/>')
        out.append(f'<text x="{132 + bw + 8:.1f}" y="{yy}" font-family="{FONT}" font-size="12" font-weight="600" fill="#1c1c1a">{text}</text>')
    out.append("</g>")
    return "\n".join(out)


def main():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        '<title id="title">LoTSS big: 6 nodes with one and two MPI ranks per node</title>',
        '<desc id="desc">Adastra GENOA, L234026 24 MS: elapsed 7.64 to 5.21 hours, peak RSS per rank 209.15 to 139.21 GiB, CPU efficiency 21.27 to 28.32 percent, energy 66.90 to 48.66 MJ.</desc>',
        '<rect width="960" height="520" rx="18" fill="#f7f9fa" stroke="#d8dee4"/>',
        f'<text x="32" y="42" font-family="{FONT}" font-size="19" font-weight="700" fill="#1c1c1a">LoTSS L234026 on Adastra GENOA — 6 nodes</text>',
        f'<text x="32" y="65" font-family="{FONT}" font-size="12" fill="#68675f">24 Measurement Sets, 121–166 MHz, fresh data copy; blue: 1 rank × 192 threads; rose: 2 ranks × 96 threads</text>',
        panel(32, 86, 436, 150, PANELS[0]),
        panel(492, 86, 436, 150, PANELS[1]),
        panel(32, 262, 436, 150, PANELS[2]),
        panel(492, 262, 436, 150, PANELS[3]),
        f'<text x="32" y="475" font-family="{FONT}" font-size="11" fill="#68675f">Source: docs/runs.md; metrics from sacct and scripts/perf_report.py. Elapsed is job wall time; memory is peak RSS per MPI rank.</text>',
        "</svg>",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(parts) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
