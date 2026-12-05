"""Report formatters for Algorithm Arena: text, JSON, Markdown, and offline HTML."""

from __future__ import annotations

import html
import json
import math
from typing import Any

from .engine import FightReport


def _fmt_num(val: float | int | None, suffix: str = "", decimals: int = 3) -> str:
    if val is None:
        return "DQ"
    if isinstance(val, int):
        return f"{val}{suffix}"
    return f"{val:.{decimals}f}{suffix}"


def render_text(report: FightReport, verbose: bool = False) -> str:
    """Render a punchy terminal fight card and regime breakdown."""
    lines: list[str] = []
    lines.append("=" * 72)
    lines.append(f"  ALGORITHM ARENA  |  Bout: {report.suite_name.upper()}")
    lines.append(f"  {report.commentary.get('intro', '')}")
    lines.append("=" * 72)
    lines.append(f"Problem     : {report.description}")
    lines.append(f"Environment : Python {report.environment['python']} on {report.environment['os']}")
    lines.append(f"Sizes (N)   : {', '.join(str(s) for s in report.sizes)}")
    lines.append(f"Regimes     : {', '.join(report.distributions)}")
    lines.append(f"Contenders  : {', '.join(report.contenders)}")

    if report.dry_run:
        lines.append("")
        lines.append("[DRY RUN] Fight card validated. Drop --dry-run to start the bout.")
        return "\n".join(lines)

    lines.append("")
    lines.append("--- TALE OF THE TAPE (Overall Summary) ---")
    header = f"{'Contender':<22} {'Pass':<7} {'Speed(ms)':<11} {'Mem(KB)':<10} {'Calls':<10} {'Wins(S/M/C)':<13} {'Scaling'}"
    lines.append(header)
    lines.append("-" * len(header))
    for s in report.analysis.contender_summaries:
        pass_str = f"{s.passed_cells}/{s.total_cells}"
        if s.disqualified:
            pass_str += " DQ"
        wins_str = f"{s.speed_wins}/{s.memory_wins}/{s.cost_wins}"
        calls_str = f"{s.mean_calls:.0f}" if s.mean_calls is not None else "DQ"
        lines.append(
            f"{s.name:<22} {pass_str:<7} {_fmt_num(s.mean_median_ms, '', 3):<11} "
            f"{_fmt_num(s.mean_peak_memory_kb, '', 2):<10} {calls_str:<10} "
            f"{wins_str:<13} {s.empirical_complexity}"
        )

    lines.append("")
    lines.append("--- WHERE EACH ALGORITHM PERFORMS BEST (Regime Matrix) ---")
    r_header = f"{'Distribution':<18} {'N':<7} {'Speed Winner':<22} {'ms':<9} {'Memory Winner':<20} {'KB':<9} {'Edge'}"
    lines.append(r_header)
    lines.append("-" * len(r_header))
    for rw in report.analysis.regime_winners:
        edge = f"{rw.speedup_vs_runner_up:.2f}x vs {rw.runner_up}" if rw.speedup_vs_runner_up and rw.runner_up else "-"
        lines.append(
            f"{rw.distribution:<18} {rw.size:<7} {(rw.speed_winner or 'NONE'):<22} "
            f"{_fmt_num(rw.speed_ms, '', 3):<9} {(rw.memory_winner or 'NONE'):<20} "
            f"{_fmt_num(rw.memory_kb, '', 2):<9} {edge}"
        )

    if report.analysis.crossovers:
        lines.append("")
        lines.append("--- CROSSOVER POINTS ---")
        for cx in report.analysis.crossovers:
            lines.append(f"  * {cx.note}")

    lines.append("")
    lines.append("--- PARETO FRONTIER & DISPATCH VERDICT ---")
    lines.append(f"  Champion        : {report.analysis.overall_champion or 'None'}")
    lines.append(f"  Pareto Frontier : {', '.join(report.analysis.pareto_frontier) or 'None'}")
    for rec in report.analysis.hybrid_recommendations:
        lines.append(f"  Dispatch Rule   : {rec}")
    lines.append("")
    lines.append(f"Referee Verdict: {report.commentary.get('verdict', '')}")

    if verbose:
        lines.append("")
        lines.append("--- RAW CELL TELEMETRY ---")
        for c in report.cells:
            status = "PASS" if c.passed else f"DQ ({c.error_message})"
            lines.append(
                f"  [{c.distribution} N={c.size}] {c.contender}: {status} | "
                f"med={c.median_ms:.4f}ms p95={c.p95_ms:.4f}ms mem={c.peak_memory_kb:.2f}KB calls={c.function_calls}"
            )
    return "\n".join(lines)


def render_json(report: FightReport) -> str:
    """Render full structured JSON telemetry."""
    return json.dumps(report.to_dict(), indent=2)


def render_markdown(report: FightReport) -> str:
    """Render GitHub-ready Markdown benchmark report."""
    lines: list[str] = []
    lines.append(f"# Algorithm Arena Report — `{report.suite_name}`")
    lines.append("")
    lines.append(f"> *{report.commentary.get('intro', '')}*")
    lines.append("")
    lines.append(f"- **Problem**: {report.description}")
    lines.append(f"- **Environment**: Python {report.environment['python']} ({report.environment['os']})")
    lines.append(f"- **Sizes**: {', '.join(str(s) for s in report.sizes)}")
    lines.append(f"- **Regimes**: {', '.join(report.distributions)}")
    lines.append(f"- **Overall Champion**: `{report.analysis.overall_champion or 'None'}`")
    lines.append(f"- **Pareto Frontier**: {', '.join(f'`{p}`' for p in report.analysis.pareto_frontier) or 'None'}")
    lines.append("")

    if report.dry_run:
        lines.append("_Dry run mode enabled. No benchmarks executed._")
        return "\n".join(lines)

    lines.append("## Tale of the Tape")
    lines.append("")
    lines.append("| Contender | Pass | Mean Median (ms) | Peak Memory (KB) | Mean Calls | Wins (Speed/Mem/Cost) | Empirical Scaling |")
    lines.append("| --- | --- | ---: | ---: | ---: | --- | --- |")
    for s in report.analysis.contender_summaries:
        pass_str = f"{s.passed_cells}/{s.total_cells}" + (" (DQ)" if s.disqualified else "")
        calls_str = f"{s.mean_calls:.0f}" if s.mean_calls is not None else "DQ"
        lines.append(
            f"| `{s.name}` | {pass_str} | {_fmt_num(s.mean_median_ms, '', 3)} | "
            f"{_fmt_num(s.mean_peak_memory_kb, '', 2)} | {calls_str} | "
            f"{s.speed_wins}/{s.memory_wins}/{s.cost_wins} | `{s.empirical_complexity}` |"
        )

    lines.append("")
    lines.append("## Regime Winners")
    lines.append("")
    lines.append("| Distribution | N | Speed Winner | Time (ms) | Memory Winner | Peak (KB) | Speedup vs Runner-Up |")
    lines.append("| --- | ---: | --- | ---: | --- | ---: | --- |")
    for rw in report.analysis.regime_winners:
        edge = f"{rw.speedup_vs_runner_up:.2f}x vs `{rw.runner_up}`" if rw.speedup_vs_runner_up and rw.runner_up else "-"
        lines.append(
            f"| `{rw.distribution}` | {rw.size} | `{rw.speed_winner or 'NONE'}` | "
            f"{_fmt_num(rw.speed_ms, '', 3)} | `{rw.memory_winner or 'NONE'}` | "
            f"{_fmt_num(rw.memory_kb, '', 2)} | {edge} |"
        )

    lines.append("")
    lines.append("## Dispatch Recommendations")
    lines.append("")
    for rec in report.analysis.hybrid_recommendations:
        lines.append(f"- {rec}")
    if report.analysis.crossovers:
        lines.append("")
        lines.append("## Crossovers Detected")
        lines.append("")
        for cx in report.analysis.crossovers:
            lines.append(f"- {cx.note}")

    lines.append("")
    lines.append(f"**Referee Verdict:** {report.commentary.get('verdict', '')}")
    return "\n".join(lines)


def _build_svg_scaling_chart(report: FightReport) -> str:
    """Build an inline SVG log-scale speed chart across sizes for the first distribution."""
    if not report.cells or not report.sizes:
        return "<p>No chart data available.</p>"

    dist = report.distributions[0]
    palette = ["#2563eb", "#dc2626", "#059669", "#d97706", "#7c3aed", "#0891b2"]
    w, h = 680, 290
    pad_l, pad_r, pad_t, pad_b = 70, 175, 25, 45
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    passing_cells = [c for c in report.cells if c.distribution == dist and c.passed and c.median_ms > 0]
    if not passing_cells:
        return "<p>No passing cells to chart.</p>"

    min_x = math.log10(max(1, min(report.sizes)))
    max_x = math.log10(max(2, max(report.sizes)))
    if min_x == max_x:
        max_x = min_x + 1.0

    ys = [math.log10(max(1e-4, c.median_ms)) for c in passing_cells]
    min_y, max_y = min(ys) - 0.2, max(ys) + 0.2
    if min_y == max_y:
        max_y = min_y + 1.0

    def tx(size: int) -> float:
        return pad_l + ((math.log10(max(1, size)) - min_x) / (max_x - min_x)) * plot_w

    def ty(ms: float) -> float:
        ly = math.log10(max(1e-4, ms))
        return pad_t + plot_h - ((ly - min_y) / (max_y - min_y)) * plot_h

    svg_parts = [
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;background:#fff;border:1px solid #e5e7eb;border-radius:10px;">',
        f'<text x="{pad_l}" y="17" font-size="12" font-weight="700" fill="#111827">Speed Scaling (log-log) — {html.escape(dist)}</text>',
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#9ca3af" stroke-width="1"/>',
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{pad_l + plot_w}" y2="{pad_t + plot_h}" stroke="#9ca3af" stroke-width="1"/>',
    ]

    for s in report.sizes:
        x = tx(s)
        svg_parts.append(
            f'<line x1="{x:.1f}" y1="{pad_t}" x2="{x:.1f}" y2="{pad_t + plot_h}" stroke="#f3f4f6" stroke-width="1"/>'
        )
        svg_parts.append(
            f'<text x="{x:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" font-size="11" fill="#4b5563">N={s}</text>'
        )

    for idx, name in enumerate(report.contenders):
        color = palette[idx % len(palette)]
        pts = sorted(
            [c for c in passing_cells if c.contender == name],
            key=lambda c: c.size,
        )
        if pts:
            coords = " ".join(f"{tx(c.size):.1f},{ty(c.median_ms):.1f}" for c in pts)
            svg_parts.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{coords}"/>'
            )
            for c in pts:
                svg_parts.append(
                    f'<circle cx="{tx(c.size):.1f}" cy="{ty(c.median_ms):.1f}" r="4" fill="{color}">'
                    f'<title>{html.escape(name)} N={c.size}: {c.median_ms:.3f} ms</title></circle>'
                )
        ly = pad_t + 18 + idx * 22
        lx = pad_l + plot_w + 15
        svg_parts.append(f'<rect x="{lx}" y="{ly - 9}" width="12" height="12" rx="2" fill="{color}"/>')
        svg_parts.append(
            f'<text x="{lx + 18}" y="{ly + 1}" font-size="11" fill="#1f2937">{html.escape(name)}</text>'
        )

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def render_html(report: FightReport) -> str:
    """Render a self-contained offline HTML dashboard."""
    summary_rows = []
    for s in report.analysis.contender_summaries:
        badge = '<span class="badge dq">DQ</span>' if s.disqualified else '<span class="badge ok">PASS</span>'
        summary_rows.append(
            "<tr>"
            f"<td><code>{html.escape(s.name)}</code></td>"
            f"<td>{s.passed_cells}/{s.total_cells} {badge}</td>"
            f"<td>{_fmt_num(s.mean_median_ms, ' ms', 3)}</td>"
            f"<td>{_fmt_num(s.mean_peak_memory_kb, ' KB', 2)}</td>"
            f"<td>{f'{s.mean_calls:.0f}' if s.mean_calls is not None else 'DQ'}</td>"
            f"<td>{s.speed_wins} / {s.memory_wins} / {s.cost_wins}</td>"
            f"<td><code>{html.escape(s.empirical_complexity)}</code></td>"
            "</tr>"
        )

    regime_rows = []
    for rw in report.analysis.regime_winners:
        edge = f"{rw.speedup_vs_runner_up:.2f}x vs {rw.runner_up}" if rw.speedup_vs_runner_up and rw.runner_up else "-"
        regime_rows.append(
            "<tr>"
            f"<td><code>{html.escape(rw.distribution)}</code></td>"
            f"<td>{rw.size}</td>"
            f"<td><strong>{html.escape(rw.speed_winner or 'NONE')}</strong></td>"
            f"<td>{_fmt_num(rw.speed_ms, ' ms', 3)}</td>"
            f"<td>{html.escape(rw.memory_winner or 'NONE')}</td>"
            f"<td>{_fmt_num(rw.memory_kb, ' KB', 2)}</td>"
            f"<td>{html.escape(edge)}</td>"
            "</tr>"
        )

    recs_html = "".join(f"<li>{html.escape(r)}</li>" for r in report.analysis.hybrid_recommendations)
    svg_chart = _build_svg_scaling_chart(report)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Algorithm Arena — {html.escape(report.suite_name)}</title>
<style>
  body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 0; background: #f8fafc; color: #0f172a; }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 28px 20px 60px; }}
  .hero {{ background: #0f172a; color: #f8fafc; padding: 24px 28px; border-radius: 14px; margin-bottom: 22px; }}
  .hero h1 {{ margin: 0 0 6px; font-size: 26px; }}
  .hero p {{ margin: 0; color: #cbd5e1; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 22px; }}
  .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px; }}
  .card .label {{ font-size: 12px; text-transform: uppercase; color: #64748b; letter-spacing: .04em; }}
  .card .val {{ font-size: 20px; font-weight: 700; margin-top: 6px; }}
  section {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
  h2 {{ margin-top: 0; font-size: 18px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid #e2e8f0; }}
  th {{ color: #475569; font-weight: 600; }}
  .badge {{ font-size: 11px; padding: 2px 7px; border-radius: 999px; font-weight: 700; }}
  .badge.ok {{ background: #dcfce7; color: #166534; }}
  .badge.dq {{ background: #fee2e2; color: #991b1b; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <h1>Algorithm Arena — {html.escape(report.suite_name)}</h1>
    <p>{html.escape(report.commentary.get('intro', ''))}</p>
  </div>
  <div class="cards">
    <div class="card"><div class="label">Overall Champion</div><div class="val">{html.escape(report.analysis.overall_champion or 'None')}</div></div>
    <div class="card"><div class="label">Pareto Frontier</div><div class="val">{html.escape(', '.join(report.analysis.pareto_frontier) or 'None')}</div></div>
    <div class="card"><div class="label">Contenders</div><div class="val">{len(report.contenders)}</div></div>
    <div class="card"><div class="label">Regime Bouts</div><div class="val">{len(report.analysis.regime_winners)}</div></div>
  </div>
  <section>
    <h2>Scaling Curve</h2>
    {svg_chart}
  </section>
  <section>
    <h2>Tale of the Tape</h2>
    <table>
      <thead><tr><th>Contender</th><th>Oracle Gate</th><th>Mean Median</th><th>Peak Memory</th><th>Mean Calls</th><th>Wins (S/M/C)</th><th>Scaling</th></tr></thead>
      <tbody>{''.join(summary_rows)}</tbody>
    </table>
  </section>
  <section>
    <h2>Where Each Algorithm Performs Best</h2>
    <table>
      <thead><tr><th>Distribution</th><th>N</th><th>Speed Winner</th><th>Time</th><th>Memory Winner</th><th>Memory</th><th>Edge</th></tr></thead>
      <tbody>{''.join(regime_rows)}</tbody>
    </table>
  </section>
  <section>
    <h2>Dispatch &amp; Referee Verdict</h2>
    <ul>{recs_html}</ul>
    <p><strong>Verdict:</strong> {html.escape(report.commentary.get('verdict', ''))}</p>
  </section>
</div>
</body>
</html>
"""


def render_report(report: FightReport, fmt: str = "text", verbose: bool = False) -> str:
    """Dispatch report rendering by format."""
    fmt_lower = fmt.lower()
    if fmt_lower == "text":
        return render_text(report, verbose=verbose)
    if fmt_lower == "json":
        return render_json(report)
    if fmt_lower in ("md", "markdown"):
        return render_markdown(report)
    if fmt_lower == "html":
        return render_html(report)
    raise ValueError(f"Unsupported output format: {fmt}. Use text, json, markdown, or html.")
