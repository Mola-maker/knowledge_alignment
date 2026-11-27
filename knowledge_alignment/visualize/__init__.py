"""Three-in-one visualization engine: Terminal, Animated SVG, HTML Dashboard, and GIF."""

from .gif_exporter import render_animated_gif
from .html_dashboard import render_html_dashboard
from .svg_charts import render_debt_and_mastery_svg, render_growth_curves_svg
from .terminal import render_terminal_report, sparkline

__all__ = [
    "render_animated_gif",
    "render_debt_and_mastery_svg",
    "render_growth_curves_svg",
    "render_html_dashboard",
    "render_terminal_report",
    "sparkline",
]
