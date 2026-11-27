"""Animated GIF and static PNG chart exporter using Pillow (optional extra)."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from ..analytics import AnalyticsReport


def _load_font(size: int, bold: bool = False):
    from PIL import ImageFont  # type: ignore

    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _interpolate_series(
    points: Sequence[Tuple[float, float]], progress: float
) -> List[Tuple[float, float]]:
    if not points:
        return []
    if len(points) == 1 or progress >= 1.0:
        return list(points)
    if progress <= 0.0:
        return [points[0]]

    max_idx = progress * (len(points) - 1)
    whole = int(max_idx)
    frac = max_idx - whole
    result = list(points[: whole + 1])
    if whole + 1 < len(points) and frac > 0.0:
        x0, y0 = points[whole]
        x1, y1 = points[whole + 1]
        result.append((x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac))
    return result


def _draw_frame(
    report: AnalyticsReport,
    progress: float,
    width: int = 880,
    height: int = 480,
):
    from PIL import Image, ImageDraw  # type: ignore

    bg = (11, 17, 32)
    card = (30, 41, 59)
    border = (51, 65, 85)
    text_main = (248, 250, 252)
    text_muted = (148, 163, 184)
    blue = (56, 189, 248)
    green = (52, 211, 153)
    amber = (245, 158, 11)
    rose = (251, 113, 133)

    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)

    f_title = _load_font(20, bold=True)
    f_sub = _load_font(12, bold=False)
    f_kpi_lbl = _load_font(10, bold=True)
    f_kpi_val = _load_font(22, bold=True)
    f_axis = _load_font(11, bold=False)

    draw.rounded_rectangle((8, 8, width - 8, height - 8), radius=14, fill=bg, outline=border, width=2)
    draw.text((34, 24), "Knowledge Alignment Journey", fill=text_main, font=f_title)
    draw.text(
        (34, 50),
        "Comprehension Over Output: Understanding, Efficiency & ROI over Sessions",
        fill=text_muted,
        font=f_sub,
    )

    series = report.series
    n = len(series)
    if n == 0:
        draw.text((width // 2 - 90, height // 2), "No sessions recorded yet", fill=text_muted, font=f_sub)
        return img

    active_idx = min(n - 1, int(round(progress * (n - 1))))
    cur = series[active_idx]

    cards = [
        (34, "UNDERSTANDING", f"{cur.understanding_index:.1f}", blue),
        (244, "EFFICIENCY", f"{cur.efficiency_index:.1f}", green),
        (454, "ALIGNMENT ROI", f"{cur.roi_index:.1f}", amber),
        (664, "OPEN DEBT", f"{cur.open_debt_count} ({cur.comprehension_coverage:.0f}% cov)", rose),
    ]
    for cx, lbl, val, col in cards:
        draw.rounded_rectangle((cx, 74, cx + 186, 132), radius=10, fill=card, outline=border, width=1)
        draw.rounded_rectangle((cx, 74, cx + 4, 132), radius=2, fill=col)
        draw.text((cx + 14, 82), lbl, fill=text_muted, font=f_kpi_lbl)
        draw.text((cx + 14, 100), val, fill=text_main, font=f_kpi_val if len(val) < 6 else _load_font(17, bold=True))

    pad_l, pad_r, pad_t, pad_b = 64, 42, 160, 62
    pw = width - pad_l - pad_r
    ph = height - pad_t - pad_b
    base_y = pad_t + ph

    def px(i: int) -> float:
        return pad_l + (pw / 2.0) if n <= 1 else pad_l + (i / (n - 1)) * pw

    def py(v: float) -> float:
        return pad_t + ph * (1.0 - max(0.0, min(100.0, v)) / 100.0)

    for tick in (0, 25, 50, 75, 100):
        gy = int(py(tick))
        draw.line((pad_l, gy, pad_l + pw, gy), fill=border if tick else (71, 85, 105), width=1)
        draw.text((pad_l - 30, gy - 6), str(tick), fill=text_muted, font=f_axis)

    u_pts = [(px(i), py(pt.understanding_index)) for i, pt in enumerate(series)]
    e_pts = [(px(i), py(pt.efficiency_index)) for i, pt in enumerate(series)]
    r_pts = [(px(i), py(pt.roi_index)) for i, pt in enumerate(series)]

    for pts, col, w in [(r_pts, amber, 3), (e_pts, green, 3), (u_pts, blue, 4)]:
        seg = _interpolate_series(pts, progress)
        if len(seg) >= 2:
            draw.line(seg, fill=col, width=w, joint="curve")
        if seg:
            lx, ly = seg[-1]
            draw.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=col, outline=bg, width=1)

    step = 1 if n <= 10 else max(1, n // 8)
    for i, pt in enumerate(series):
        if i % step == 0 or i == n - 1:
            draw.text((int(px(i)) - 8, base_y + 10), f"S{pt.index}", fill=text_muted, font=f_axis)

    # Legend & active session footer
    draw.ellipse((36, height - 28, 46, height - 18), fill=blue)
    draw.text((52, height - 30), "Understanding", fill=text_main, font=f_axis)
    draw.ellipse((158, height - 28, 168, height - 18), fill=green)
    draw.text((174, height - 30), "Efficiency", fill=text_main, font=f_axis)
    draw.ellipse((256, height - 28, 266, height - 18), fill=amber)
    draw.text((272, height - 30), "ROI", fill=text_main, font=f_axis)
    draw.text(
        (width - 310, height - 30),
        f"S{cur.index}/{n}: {cur.concept[:28]}",
        fill=text_muted,
        font=f_axis,
    )
    return img


def render_animated_gif(
    report: AnalyticsReport,
    gif_path: Path,
    png_path: Optional[Path] = None,
    frames: int = 36,
    duration_ms: int = 85,
) -> Path:
    """Render an animated GIF of the growth curves (and optional final PNG frame)."""
    try:
        import PIL  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            "Animated GIF/PNG export requires Pillow. Install with: pip install 'knowledge-alignment[gif]'"
        ) from exc

    gif_path = Path(gif_path)
    gif_path.parent.mkdir(parents=True, exist_ok=True)

    rendered_frames = []
    draw_frames = max(6, frames)
    for step in range(draw_frames):
        progress = step / (draw_frames - 1)
        rendered_frames.append(_draw_frame(report, progress=progress))

    final_frame = rendered_frames[-1]
    durations = [duration_ms] * (len(rendered_frames) - 1) + [1800]

    rendered_frames[0].save(
        gif_path,
        save_all=True,
        append_images=rendered_frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )

    if png_path is not None:
        png_path = Path(png_path)
        png_path.parent.mkdir(parents=True, exist_ok=True)
        final_frame.save(png_path)

    return gif_path
