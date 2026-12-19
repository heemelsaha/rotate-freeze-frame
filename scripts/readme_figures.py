"""Draw the two README figures from the invented replay and the saved results."""

import base64
import json
from pathlib import Path

from rotate.screens.film import Screen
from rotate.screens.unthrown import review

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "docs/figures"
INK, SOFT, RULE, PAPER, CARD = "#0e0e0d", "#57524a", "#cfc8ba", "#f1ebdf", "#f8f4ec"
ORANGE, TEXT, BLUE, GREY, WELL = "#ff6b2c", "#b23f0a", "#2b5c8a", "#d9d2c4", "#e6dfd1"
PLAYER = "#c9460f"
HOLD = 25  # frames to rest on the last picture before the play repeats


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


def replay():
    clips = json.loads((ROOT / "docs/study_b/pass-demo.json").read_text())
    clip = review(Screen.model_validate(next(c for c in clips if c["id"] == "Relay")))
    frames, windows = clip["frames"], clip["windows"]
    n = len(frames)
    total = n - 1 + HOLD
    length = f"{total * 0.08:.2f}s"  # 25 frames a second at half speed

    def moving(name, values, tag="animate", extra="", mode="linear"):
        """Hold each value until the next change, and the last one until the repeat."""
        if len(set(values)) == 1:
            return ""
        keep = [
            i
            for i in range(n)
            if i in (0, n - 1) or not values[i - 1] == values[i] == values[i + 1]
        ]
        times = ";".join(f"{i / total:.5f}" for i in keep) + ";1"
        points = ";".join(values[i] for i in keep) + ";" + values[-1]
        return (
            f'<{tag} attributeName="{name}" {extra}values="{points}" keyTimes="{times}" '
            f'calcMode="{mode}" dur="{length}" repeatCount="indefinite"/>'
        )

    def spot(frame, k):
        x, y = frame[k]
        return 260 + y * 8.9, 112 - x * 8.9

    def shown(role):
        return [
            "1"
            if any(
                w["role"] == role and w["start"] <= t and (w["end"] is None or t < w["end"])
                for w in windows
            )
            else "0"
            for t in range(n)
        ]

    still = 10  # the picture where animation is not supported
    out = [header(1, "One play and its passing windows", 1000)]
    out.append(f'<rect x="32" y="104" width="456" height="440" rx="10" fill="{CARD}"/>')
    out.append(
        '<g transform="translate(260 112) scale(8.9)" fill="none" stroke="#b5ad9e" '
        'stroke-width=".17"><path d="M-24.7 1H24.7V46H-24.7Z M-8 46V27H8V46 '
        'M-22 46V32A23.2 23.2 0 0 1 22 32V46M-3 42H3"/><circle cy="27" r="6"/>'
        f'<circle cy="40.7" r=".8" stroke="{PLAYER}"/></g>'
    )
    for k in "SABC":
        on = shown(k)
        a, b = [spot(f, "H") for f in frames], [spot(f, k) for f in frames]
        parts = ""
        for name, path, axis in (("x1", a, 0), ("y1", a, 1), ("x2", b, 0), ("y2", b, 1)):
            parts += moving(name, [f"{p[axis]:.1f}" for p in path])
        (x1, y1), (x2, y2) = a[still], b[still]
        ring = moving("cx", [f"{p[0]:.1f}" for p in b]) + moving("cy", [f"{p[1]:.1f}" for p in b])
        out.append(
            f'<g opacity="{on[still]}">{moving("opacity", on, mode="discrete")}'
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{PLAYER}" '
            f'stroke-width="2.4" stroke-dasharray="6 5">{parts}</line>'
            f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="22" fill="none" stroke="{PLAYER}" '
            f'stroke-width="2.6">{ring}</circle></g>'
        )
    for k in "hsabcHSABC":
        path = [spot(f, k) for f in frames]
        x, y = path[still]
        shape = (
            f'<circle r="14.5" fill="{PLAYER}"/>'
            if k.isupper()
            else f'<rect x="-13" y="-13" width="26" height="26" fill="{BLUE}"/>'
        )
        if k == "H":
            shape += f'<circle cx="12.5" cy="-11" r="5" fill="#ffc040" stroke="{INK}"/>'
        slide = moving(
            "transform",
            [f"{a:.1f} {b:.1f}" for a, b in path],
            "animateTransform",
            'type="translate" ',
        )
        out.append(
            f'<g transform="translate({x:.1f} {y:.1f})">{slide}{shape}'
            f"{text(0, 5.5, k, 16, '#fff', 's', 'middle', 700)}</g>"
        )
    left, wide = 556, 412
    out.append(text(528, 130, "PASSING WINDOWS, SECONDS AFTER THE SCREEN", 12, SOFT, "m"))
    for i, k in enumerate("SABC"):
        y = 150 + i * 52
        out.append(text(528, y + 25, k, 18, weight=600))
        out.append(f'<rect x="{left}" y="{y}" width="{wide}" height="36" rx="4" fill="{WELL}"/>')
        for w in windows:
            if w["role"] == k:
                end = n - 1 if w["end"] is None else w["end"]
                x = left + wide * w["start"] / (n - 1)
                span = wide * (end - w["start"]) / (n - 1)
                out.append(
                    f'<rect x="{x:.1f}" y="{y}" width="{span:.1f}" height="36" rx="4" '
                    f'fill="{ORANGE}"/>'
                )
    for second in range(4):
        x = left + wide * second * 25 / (n - 1)
        out.append(text(f"{x:.1f}", 378, f"{second}.0", 12, SOFT, "m", "middle"))
    marks = [f"{wide * t / (n - 1):.1f} 0" for t in range(n)]
    slide = moving("transform", marks, "animateTransform", 'type="translate" ')
    out.append(
        f'<g transform="translate({marks[still]})">'
        f"{slide}"
        f'<path d="M{left} 144V358" stroke="{INK}" stroke-width="2.5"/></g>'
    )
    key = (
        (f'<circle cx="537" cy="424" r="9" fill="{PLAYER}"/>', 430, "Attackers. H has the ball"),
        (f'<rect x="528" y="447" width="18" height="18" fill="{BLUE}"/>', 462, "Defenders"),
        (
            f'<circle cx="537" cy="488" r="8.5" fill="none" stroke="{PLAYER}" stroke-width="2.6"/>',
            494,
            "Open for a pass",
        ),
    )
    for mark, y, words in key:
        out.append(mark + text(558, y, words, 16, SOFT))
    out.append(text(528, 540, "Invented play, shown at half speed", 14, SOFT))
    spans = ", ".join(
        f"{w['role']} from {w['start'] / 25:.2f}"
        + (f" to {w['end'] / 25:.2f}" if w["end"] else " to the end")
        for w in windows
    )
    return page(
        1000, 568, "One play and its passing windows", f"Windows in seconds: {spans}.", "".join(out)
    )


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


def figures():
    return {"replay.svg": replay(), "openings.svg": openings()}


if __name__ == "__main__":
    FIGURES.mkdir(exist_ok=True)
    for name, body in figures().items():
        (FIGURES / name).write_text(body, encoding="utf-8")
