"""Three-in-one visualization engine: Terminal, Animated SVGs, HTML Dashboard, and GIF."""

from .certificate_svg import compute_attestation_fingerprint, render_apache_certificate_svg
from .gif_exporter import render_animated_gif
from .html_dashboard import render_html_dashboard
from .stack_svg import render_language_stacks_svg, render_single_stack_card_svg
from .svg_charts import render_debt_and_mastery_svg, render_growth_curves_svg
from .terminal import render_terminal_report, sparkline

__all__ = [
    "compute_attestation_fingerprint",
    "render_animated_gif",
    "render_apache_certificate_svg",
    "render_debt_and_mastery_svg",
    "render_growth_curves_svg",
    "render_html_dashboard",
    "render_language_stacks_svg",
    "render_single_stack_card_svg",
    "render_terminal_report",
    "sparkline",
]
