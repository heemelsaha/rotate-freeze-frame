"""Draw the two README figures from the SkillCorner games.

The chart uses the saved results. Pass --data to draw the play from the tracking files.
"""

import argparse
import base64
import json
import math
from pathlib import Path

from rotate.screens.film import ROLES

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "docs/figures"
INK, SOFT, RULE, PAPER, CARD = "#0e0e0d", "#57524a", "#cfc8ba", "#f1ebdf", "#f8f4ec"
ORANGE, TEXT, BLUE, GREY, WELL = "#ff6b2c", "#b23f0a", "#2b5c8a", "#d9d2c4", "#e6dfd1"
PLAYER, COURT, YELLOW = "#c9460f", "#b5ad9e", "#ffc040"
GAME, PLAY = "114243", "fc797c91"
WINDOWS = [("C", 7, 10), ("A", 16, None), ("B", 28, None)]  # frames after the screen, 25 a second
PASS = 45  # the handler passes to A, who makes a three


def text(x, y, words, size=15, fill=INK, kind="s", anchor="start", weight=400):
    return (
        f'<text class="{kind}" x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}">{words}</text>'
    )


def page(width, height, title, description, body):
    fonts = "".join(
        f'@font-face{{font-family:"{name}";font-weight:400 700;src:url(data:font/woff2;base64,'
        f'{base64.b64encode((ROOT / "docs/fonts" / file).read_bytes()).decode()}) format("woff2")}}'
        for name, file in (
            ("Instrument Sans", "instrument-sans-latin.woff2"),
            ("JetBrains Mono", "jetbrains-mono-latin.woff2"),
        )
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
        f'height="{height}" role="img" aria-labelledby="t d"><title id="t">{title}</title>'
        f'<desc id="d">{description}</desc><style>{fonts}'
        '.s{font-family:"Instrument Sans",system-ui,sans-serif}'
        '.m{font-family:"JetBrains Mono",ui-monospace,monospace}</style>'
        f'<rect width="{width}" height="{height}" rx="14" fill="{PAPER}"/>{body}</svg>\n'
    )


def header(number, title, width):
    return (
        f'<path d="M32 30H{width - 32}" stroke="{INK}" stroke-width="2"/>'
        + text(32, 56, f"FIGURE {number}", 13, TEXT, "m")
        + text(32, 84, title, 22, weight=600)
    )


def replay(data):
    """Draw one play from the tracking data and return its pictures."""
    from PIL import Image, ImageColor, ImageDraw, ImageFont
    from wait_study import extract

    found = [r for r in extract(data, GAME) if r["key"].startswith(PLAY)]
    if len(found) != 1:
        raise ValueError("Play not found")
    play = found[0]
    windows = [(w["role"], w["start"], w["end"]) for w in play["ws"]]
    if windows != WINDOWS or play["target"] != "A" or len(play["x"]) != PASS:
        raise ValueError("Play does not match the README")
    frames = play["x"] if play["x"][..., 0].max() <= 0 else -play["x"]
    scale = 3  # draw large, then halve for smooth edges
    n = len(frames)

    def font(size, kind="instrument-sans", weight=400):
        face = ImageFont.truetype(ROOT / f"docs/fonts/{kind}-latin.woff2", size * scale)
        face.set_variation_by_axes([weight])
        return face

    mono, small, body = font(13, "jetbrains-mono"), font(14), font(16)
    title, name, badge = font(22, weight=600), font(18, weight=600), font(16, weight=700)

    def picture(t):
        image = Image.new("RGB", (1000 * scale, 568 * scale), PAPER)
        draw = ImageDraw.Draw(image)

        def box(x0, y0, x1, y1, fill=None, radius=0, outline=None, width=0):
            draw.rounded_rectangle(
                [v * scale for v in (x0, y0, x1, y1)],
                radius * scale,
                fill,
                outline,
                round(width * scale),
            )

        def ring(x, y, r, fill=None, outline=None, width=0):
            draw.ellipse(
                [v * scale for v in (x - r, y - r, x + r, y + r)],
                fill,
                outline,
                round(width * scale),
            )

        def line(points, fill, width):
            draw.line([(x * scale, y * scale) for x, y in points], fill, round(width * scale))

        def put(x, y, words, face, fill=INK, anchor="ls"):
            draw.text((x * scale, y * scale), words, fill, face, anchor)

        def spot(x, y):
            return 260 + y * 8.9, 112 - x * 8.9

        line([(32, 30), (968, 30)], INK, 2)
        put(32, 56, "FIGURE 1", mono, TEXT)
        put(32, 84, "Passing windows on a real play", title)
        box(32, 104, 488, 544, CARD, 10)
        for points in (
            [(-1, -24.7), (-1, 24.7), (-46, 24.7), (-46, -24.7), (-1, -24.7)],
            [(-46, -8), (-27, -8), (-27, 8), (-46, 8)],
            [(-46, -22), (-32, -22)],
            [(-46, 22), (-32, 22)],
            [(-42, -3), (-42, 3)],
        ):
            line([spot(*q) for q in points], COURT, 1.5)
        turn = [
            math.atan2(8.7, 22) + i / 60 * (math.pi - 2 * math.atan2(8.7, 22)) for i in range(61)
        ]
        arc = math.hypot(22, 8.7)
        line([spot(-40.7 + arc * math.sin(a), -arc * math.cos(a)) for a in turn], COURT, 1.5)
        ring(*spot(-27, 0), 53.4, outline=COURT, width=1.5)
        ring(*spot(-40.7, 0), 7.1, outline=PLAYER, width=1.5)

        where = {k: spot(*frames[t][i]) for i, k in enumerate(ROLES)}
        for k, start, end in windows:
            if start <= t and (end is None or t < end):
                (x0, y0), (x1, y1) = where["H"], where[k]
                steps = int(math.dist((x0, y0), (x1, y1)) // 11)
                for i in range(steps):
                    u, v = i / steps, (i + 0.55) / steps
                    line([(x0 + (x1 - x0) * w, y0 + (y1 - y0) * w) for w in (u, v)], PLAYER, 2.4)
                ring(x1, y1, 22, CARD, PLAYER, 2.6)
        for k in "hsabcSABCH":
            x, y = where[k]
            if k.isupper():
                ring(x, y, 14.5, PLAYER)
            else:
                box(x - 13, y - 13, x + 13, y + 13, BLUE)
            if k == "H":
                ring(x + 12.5, y - 11, 5, YELLOW, INK, 1)
            put(x, y, k, badge, "#ffffff", "mm")

        left, wide = 556, 412
        put(528, 130, "PASSING WINDOWS, SECONDS AFTER THE SCREEN", font(12, "jetbrains-mono"), SOFT)
        for i, k in enumerate("SABC"):
            y = 150 + i * 52
            put(528, y + 25, k, name)
            box(left, y, left + wide, y + 36, WELL, 4)
            for role, start, end in windows:
                if role == k:
                    stop = n if end is None else end
                    box(left + wide * start / n, y, left + wide * stop / n, y + 36, ORANGE, 4)
        for tick in (0, 0.5, 1, 1.5):
            put(left + wide * tick * 25 / n, 378, f"{tick:.1f}", mono, SOFT, "ms")
        x = left + wide * t / (n - 1)
        line([(x, 144), (x, 358)], INK, 2.5)
        ring(537, 414, 9, PLAYER)
        put(558, 420, "Attackers. H has the ball", body, SOFT)
        box(528, 433, 546, 451, BLUE)
        put(558, 448, "Defenders", body, SOFT)
        ring(537, 470, 9.5, outline=PLAYER, width=2.6)
        put(558, 476, "Open for a pass", body, SOFT)
        put(528, 520, "Liga ACB 2025-26, game 114243, first quarter", small, SOFT)
        put(528, 540, "Half speed. Tracking data: SkillCorner", small, SOFT)
        return image.resize((1500, 852), Image.Resampling.LANCZOS)

    pictures = [picture(t) for t in range(n)]
    # Exact page colours, with the blends that smooth edges need
    pairs = [(a, b) for a in (PAPER, CARD, WELL) for b in (INK, SOFT, PLAYER, BLUE, ORANGE, COURT)]
    pairs += [("#ffffff", PLAYER), ("#ffffff", BLUE), (PLAYER, BLUE), (YELLOW, INK), (INK, ORANGE)]
    shades = []
    for a, b in pairs:
        start, stop = ImageColor.getrgb(a), ImageColor.getrgb(b)
        for i in range(9):
            shade = tuple(round(u + (v - u) * i / 8) for u, v in zip(start, stop, strict=True))
            if shade not in shades:
                shades.append(shade)
    palette = Image.new("P", (1, 1))
    palette.putpalette([v for shade in shades[:256] for v in shade])
    return [q.quantize(palette=palette, dither=Image.Dither.NONE) for q in pictures]


def openings():
    results = json.loads((ROOT / "artifacts/validation/lo1.json").read_text())["horizons"]
    kinds = (
        ("active", INK, "#f1ebdf", "Still open"),
        ("covered", BLUE, "#ffffff", "Closed, someone else open"),
        ("lost", ORANGE, INK, "Closed, nobody open"),
        ("stopped", GREY, INK, "Not known"),
    )
    out = [header(2, "What happened to 664 first openings", 1000)]
    said = []
    for i, frame in enumerate(("10", "15", "20")):
        row = results[frame]
        count = sum(row[k] for k, *_ in kinds)
        if count != 664:
            raise ValueError("Openings do not add up")
        y, x = 112 + i * 62, 120.0
        out.append(text(32, y + 30, f"{int(frame) / 25:.2f} s", 17, kind="m"))
        for k, fill, ink, _ in kinds:
            width = 848 * row[k] / count
            out.append(
                f'<rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="46" fill="{fill}"/>'
                + text(f"{x + width / 2:.1f}", y + 30, row[k], 17, ink, "m", "middle")
            )
            x += width
        said.append(
            f"At {int(frame) / 25:.2f} seconds: "
            + ", ".join(f"{label.lower()} {row[k]}" for k, _, _, label in kinds)
        )
    for x, (_, fill, _, label) in zip((120, 254, 516, 734), kinds, strict=True):
        out.append(f'<rect x="{x}" y="312" width="14" height="14" rx="2" fill="{fill}"/>')
        out.append(text(x + 22, 325, label, 16, SOFT))
    out.append(f'<path d="M32 350H968" stroke="{RULE}"/>')
    out.append(
        text(32, 376, "Seconds since the opening. Seven Liga ACB games, SkillCorner.", 14, SOFT)
    )
    return page(
        1000, 396, "What happened to 664 first openings", ". ".join(said) + ".", "".join(out)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="folder with the SkillCorner games")
    args = parser.parse_args()
    FIGURES.mkdir(exist_ok=True)
    (FIGURES / "openings.svg").write_text(openings(), encoding="utf-8")
    if args.data:
        first, *rest = replay(args.data)
        first.save(
            FIGURES / "play.gif",
            save_all=True,
            append_images=rest,
            duration=[80] * len(rest) + [2400],
            loop=0,
            optimize=False,
        )
