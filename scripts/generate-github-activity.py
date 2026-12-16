#!/usr/bin/env python3
"""Generate a GitHub activity graphic from public GitHub data."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_SVG = ROOT / "assets" / "github-activity.svg"
OUTPUT_PNG = ROOT / "assets" / "github-activity.png"
USERNAME = os.environ.get("GITHUB_USERNAME", "PAPA-CHUWE")
TODAY = date.today()
START = date(TODAY.year, 1, 1)
NAVY = "#001C5D"
EMERALD = "#00845D"
IVORY = "#F7F2E9"
INK = "#17212A"
MUTED = "#665F56"
GREEN_SCALE = ["#eee5d8", "#c7dfcc", "#8cc89e", "#43a775", "#087b55"]


def fetch_json(url: str) -> dict | list | None:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "PAPA-CHUWE-profile-activity-generator",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


class ContributionParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.days: dict[date, int] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "rect":
            return
        values = dict(attrs)
        raw_date = values.get("data-date")
        raw_count = values.get("data-count")
        if raw_date and raw_count:
            try:
                self.days[date.fromisoformat(raw_date)] = int(raw_count)
            except ValueError:
                pass


def fetch_contributions() -> dict[date, int] | None:
    url = f"https://github.com/users/{USERNAME}/contributions?to={TODAY.isoformat()}"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            parser = ContributionParser()
            parser.feed(response.read().decode("utf-8", errors="replace"))
            return parser.days or None
    except (urllib.error.URLError, TimeoutError):
        return None


def collect_stats() -> dict:
    repositories = fetch_json(
        f"https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100"
    )
    pull_requests = fetch_json(
        "https://api.github.com/search/issues?"
        + urllib.parse.urlencode({"q": f"author:{USERNAME} type:pr", "per_page": 1})
    )
    language_bytes: Counter[str] = Counter()
    stars = 0
    if isinstance(repositories, list):
        for repository in repositories:
            if repository.get("fork"):
                continue
            stars += repository.get("stargazers_count", 0)
            languages = fetch_json(repository.get("languages_url", ""))
            if isinstance(languages, dict):
                language_bytes.update(languages)

    total_bytes = sum(language_bytes.values())
    language_names = ["Python", "TypeScript", "Java"]
    language_values = [language_bytes.get(name, 0) for name in language_names]
    top_total = sum(language_values)
    language_percentages = (
        [round(value / total_bytes * 100) for value in language_values]
        if total_bytes
        else [0, 0, 0]
    )
    other_percentage = max(0, 100 - sum(language_percentages)) if total_bytes else 0

    return {
        "repositories": len(repositories) if isinstance(repositories, list) else None,
        "pull_requests": pull_requests.get("total_count")
        if isinstance(pull_requests, dict)
        else None,
        "stars": stars if isinstance(repositories, list) else None,
        "language_percentages": language_percentages + [other_percentage],
        "language_bytes": total_bytes,
        "contributions": fetch_contributions(),
    }


def esc(value: str) -> str:
    return (value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def text(x: int, y: int, value: str, size: int, *, serif: bool = False,
         weight: int = 400, italic: bool = False, fill: str = INK) -> str:
    family = "Georgia, 'Times New Roman', serif" if serif else "Arial, sans-serif"
    style = "font-style:italic;" if italic else ""
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" style="{style}">{esc(value)}</text>')


def contribution_cells(values: dict[date, int] | None) -> str:
    first_sunday = START - timedelta(days=(START.weekday() + 1) % 7)
    cell = 20
    gap = 5
    x0, y0 = 72, 325
    shapes = []
    for week in range(54):
        for weekday in range(7):
            day = first_sunday + timedelta(days=week * 7 + weekday)
            if day.year != TODAY.year:
                continue
            count = values.get(day, 0) if values is not None else 0
            level = min(4, int(count > 0) + int(count >= 3) + int(count >= 6) + int(count >= 10))
            color = GREEN_SCALE[level] if values is not None else "#e9e2d7"
            shapes.append(
                f'<rect x="{x0 + week * (cell + gap)}" y="{y0 + weekday * (cell + gap)}" '
                f'width="{cell}" height="{cell}" rx="4" fill="{color}" '
                f'data-date="{day.isoformat()}" data-count="{count}"/>'
            )
    return "\n".join(shapes)


def activity_svg(stats: dict) -> str:
    width, height = 1536, 1080
    repo_count = str(stats["repositories"]) if stats["repositories"] is not None else "Unavailable"
    pr_count = str(stats["pull_requests"]) if stats["pull_requests"] is not None else "Unavailable"
    stars = str(stats["stars"]) if stats["stars"] is not None else "Unavailable"
    contributions = stats["contributions"]
    contribution_note = (
        f"{sum(contributions.values())} contributions in {TODAY.year}"
        if contributions is not None else "Contribution data unavailable"
    )
    percentages = stats["language_percentages"]
    bar_colors = [NAVY, EMERALD, "#69b984", "#a7d4b3"]
    bar_x, bar_y, bar_width = 810, 814, 628
    bar_parts = []
    cursor = bar_x
    for percentage, color in zip(percentages, bar_colors):
        segment = bar_width * percentage / 100
        if segment:
            bar_parts.append(
                f'<rect x="{cursor:.1f}" y="{bar_y}" width="{segment:.1f}" height="46" fill="{color}"/>'
            )
            cursor += segment
    language_labels = ["Python", "TypeScript", "Java", "Other"]
    language_legend = []
    legend_xs = [806, 1005, 1210, 1363]
    for x, label, percentage, color in zip(legend_xs, language_labels, percentages, bar_colors):
        language_legend.append(
            f'<circle cx="{x}" cy="914" r="10" fill="{color}"/>'
            + text(x + 24, 922, f"{label} {percentage}%" if stats["language_bytes"] else f"{label} —", 18)
        )
    months = [("Jan", 0), ("Feb", 4), ("Mar", 8), ("Apr", 13), ("May", 17),
              ("Jun", 21), ("Jul", 26), ("Aug", 30), ("Sep", 34), ("Oct", 39),
              ("Nov", 43), ("Dec", 47)]
    month_labels = "".join(text(72 + week * 25, 300, month, 18, serif=True) for month, week in months)
    weekdays = "".join(text(41, 350 + row * 25, label, 16, serif=True) for row, label in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]))
    activity_count = text(117, 258, "Contribution activity", 34, serif=True, weight=700)
    status_text = text(1050, 258, contribution_note, 17, fill=MUTED)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <linearGradient id="ivory" x2="0" y2="1"><stop stop-color="#FBF8F2"/><stop offset="1" stop-color="{IVORY}"/></linearGradient>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="7" stdDeviation="9" flood-color="#554637" flood-opacity=".11"/></filter>
  <clipPath id="barclip"><rect x="{bar_x}" y="{bar_y}" width="{bar_width}" height="46" rx="16"/></clipPath>
</defs>
<rect width="100%" height="100%" fill="url(#ivory)"/>
<path d="M53 49h8v122" stroke="{EMERALD}" stroke-width="2"/><circle cx="57" cy="49" r="8" fill="{EMERALD}"/>
{text(111, 103, "GitHub activity", 68, serif=True, weight=700)}
{text(111, 151, "A record of building", 34, serif=True, italic=True)}
<path d="M112 174h140" stroke="{EMERALD}" stroke-width="4"/>
<!-- laptop, foliage, and books -->
<g transform="translate(1128 35)" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="156" cy="72" r="86" fill="#dbe7d0" opacity=".72" stroke="none"/>
  <path d="M80 136Q55 87 25 67M70 115Q48 109 34 91M60 98Q66 68 86 47M77 130Q99 94 113 74M54 92Q32 82 19 62" fill="none" stroke="{EMERALD}" stroke-width="5"/>
  <path d="M28 66q-22-3-30-25 23 2 30 25M34 91q-21 2-34-15 21-7 34 15M86 48q-5-22 12-40 8 23-12 40M113 74q19-10 37 1-17 15-37-1M60 98q-20 1-33-17 20-7 33 17" fill="{EMERALD}" stroke="none"/>
  <rect x="117" y="28" width="180" height="117" rx="13" fill="{NAVY}" stroke="#17334b" stroke-width="3"/>
  <path d="M125 43h164" stroke="#cbd7db" stroke-width="2"/>
  <text x="140" y="82" fill="#fff" font-family="Arial" font-size="27">&lt;/&gt;</text>
  <path d="M142 99h90M142 113h58M142 127h77" stroke="#77bf8b" stroke-width="4"/>
  <path d="M103 149h207l-12 10H112z" fill="#eae3d8" stroke="{NAVY}" stroke-width="2"/>
  <rect x="302" y="128" width="76" height="18" rx="8" fill="{EMERALD}" stroke="{NAVY}" stroke-width="2"/>
  <rect x="309" y="107" width="71" height="18" rx="8" fill="#fffaf1" stroke="{NAVY}" stroke-width="2"/>
  <path d="M8 162h386" stroke="{NAVY}" stroke-width="2"/>
</g>
<rect x="38" y="204" width="1460" height="438" rx="17" fill="#fbf8f1" stroke="#bdb3a6" filter="url(#shadow)"/>
<circle cx="83" cy="245" r="8" fill="{EMERALD}"/>{activity_count}{status_text}
{month_labels}{weekdays}{contribution_cells(contributions)}
{text(1180, 604, "Less", 18, serif=True, italic=True)}
{''.join(f'<rect x="1240" y="580" width="28" height="27" rx="5" fill="{color}"/>' for color in GREEN_SCALE)}
{text(1390, 604, "More", 18, serif=True, italic=True)}
<rect x="38" y="673" width="681" height="331" rx="17" fill="#fbf8f1" stroke="#bdb3a6" filter="url(#shadow)"/>
<circle cx="83" cy="717" r="8" fill="{EMERALD}"/>{text(113, 729, "Repository highlights", 31, serif=True, weight=700)}
<!-- line icons -->
<g fill="none" stroke="{NAVY}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
  <path d="M75 772l20-11 20 11-20 11zM75 781l20 11 20-11M75 790l20 11 20-11"/>
  <path d="M79 838v25m0-25h20q8 0 8 8v17m-28-25a5 5 0 1 0 0 .1m28 25a5 5 0 1 0 0 .1"/>
  <path d="M95 900l6 13 14 2-10 10 2 14-12-7-12 7 2-14-10-10 14-2z"/>
</g>
{text(155, 786, "Public repositories", 23, serif=True)}{text(637, 786, repo_count, 25, serif=True, fill=EMERALD)}
<path d="M76 808h608M76 878h608" stroke="#d5cdc2"/>
{text(155, 855, "Pull requests", 23, serif=True)}{text(637, 855, pr_count, 25, serif=True, fill=EMERALD)}
{text(155, 925, "Stars earned", 23, serif=True)}{text(637, 925, stars, 25, serif=True, fill=EMERALD)}
<rect x="752" y="673" width="746" height="331" rx="17" fill="#fbf8f1" stroke="#bdb3a6" filter="url(#shadow)"/>
<circle cx="797" cy="717" r="8" fill="{EMERALD}"/>{text(827, 729, "Most used languages", 31, serif=True, weight=700)}
<g clip-path="url(#barclip)">{''.join(bar_parts)}</g>
{''.join(language_legend)}
{text(40, 1048, f"Source: GitHub public API and contribution calendar · Updated {TODAY.isoformat()}", 14, fill=MUTED)}
</svg>'''


def main() -> None:
    OUTPUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    stats = collect_stats()
    svg = activity_svg(stats)
    OUTPUT_SVG.write_text(svg, encoding="utf-8")
    render_png(stats)
    print(json.dumps({key: (len(value) if isinstance(value, dict) else value) for key, value in stats.items()}, indent=2))
    print(f"Wrote {OUTPUT_SVG.relative_to(ROOT)} and {OUTPUT_PNG.relative_to(ROOT)}")


def render_png(stats: dict) -> None:
    image = Image.new("RGB", (1536, 1080), IVORY)
    draw = ImageDraw.Draw(image)
    font_root = Path("/System/Library/Fonts/Supplemental")

    def font(size: int, serif: bool = False, bold: bool = False, italic: bool = False):
        suffix = (" Bold Italic" if bold and italic else " Bold" if bold else " Italic" if italic else "")
        path = font_root / ("Georgia" + suffix + ".ttf" if serif else "Arial.ttf")
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            return ImageFont.load_default(size=size)

    def label(x, y, value, size, serif=False, bold=False, italic=False, fill=INK):
        draw.text((x, y), value, font=font(size, serif, bold, italic), fill=fill)

    def card(box):
        draw.rounded_rectangle(box, 17, fill="#fbf8f1", outline="#bdb3a6", width=2)

    # Header and botanical laptop illustration.
    draw.line((57, 49, 57, 171), fill=EMERALD, width=2)
    draw.ellipse((49, 41, 65, 57), fill=EMERALD)
    label(111, 30, "GitHub activity", 68, serif=True, bold=True)
    label(111, 111, "A record of building", 34, serif=True, italic=True)
    draw.line((112, 174, 252, 174), fill=EMERALD, width=4)
    draw.ellipse((1275, 21, 1447, 193), fill="#dbe7d0")
    draw.line((1190, 155, 1285, 56), fill=EMERALD, width=5)
    for x, y in [(1215, 127), (1234, 103), (1251, 83), (1272, 62)]:
        draw.ellipse((x - 13, y - 6, x + 11, y + 6), fill=EMERALD)
    draw.rounded_rectangle((1305, 28, 1484, 146), 13, fill=NAVY, outline="#17334b", width=3)
    label(1331, 46, "</>", 28, fill="#ffffff")
    for y, end in [(94, 1454), (111, 1410), (127, 1440)]:
        draw.line((1334, y, end, y), fill="#77bf8b", width=4)
    draw.line((1170, 157, 1492, 157), fill=NAVY, width=2)
    draw.rounded_rectangle((1484, 119, 1510, 138), 8, fill=EMERALD, outline=NAVY, width=2)
    draw.rounded_rectangle((1490, 97, 1512, 115), 8, fill="#fffaf1", outline=NAVY, width=2)

    # Contribution heatmap with real daily counts or an explicitly unavailable blank state.
    card((38, 204, 1498, 642))
    draw.ellipse((75, 237, 91, 253), fill=EMERALD)
    label(117, 220, "Contribution activity", 32, serif=True, bold=True)
    values = stats["contributions"]
    status = f"{sum(values.values())} contributions in {TODAY.year}" if values is not None else "Contribution data unavailable"
    label(1050, 237, status, 17, fill=MUTED)
    months = [("Jan", 0), ("Feb", 4), ("Mar", 8), ("Apr", 13), ("May", 17), ("Jun", 21),
              ("Jul", 26), ("Aug", 30), ("Sep", 34), ("Oct", 39), ("Nov", 43), ("Dec", 47)]
    for month, week in months:
        label(72 + week * 25, 274, month, 18, serif=True)
    for row, name in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]):
        label(41, 310 + row * 25, name, 16, serif=True)
    first_sunday = START - timedelta(days=(START.weekday() + 1) % 7)
    for week in range(54):
        for weekday in range(7):
            day = first_sunday + timedelta(days=week * 7 + weekday)
            if day.year != TODAY.year:
                continue
            count = values.get(day, 0) if values is not None else 0
            level = min(4, int(count > 0) + int(count >= 3) + int(count >= 6) + int(count >= 10))
            color = GREEN_SCALE[level] if values is not None else "#e9e2d7"
            x, y = 72 + week * 25, 300 + weekday * 25
            draw.rounded_rectangle((x, y, x + 20, y + 20), 4, fill=color)
    label(1180, 597, "Less", 18, serif=True, italic=True)
    for index, color in enumerate(GREEN_SCALE):
        draw.rounded_rectangle((1240 + index * 42, 580, 1268 + index * 42, 607), 5, fill=color)
    label(1390, 597, "More", 18, serif=True, italic=True)

    # Repository highlights.
    card((38, 673, 719, 1004))
    draw.ellipse((75, 709, 91, 725), fill=EMERALD)
    label(113, 691, "Repository highlights", 31, serif=True, bold=True)
    names = ["Public repositories", "Pull requests", "Stars earned"]
    metric_values = [stats["repositories"], stats["pull_requests"], stats["stars"]]
    for index, (name, value) in enumerate(zip(names, metric_values)):
        y = 760 + index * 71
        draw.line((78, y + 50, 685, y + 50), fill="#d5cdc2", width=1)
        if index == 0:
            draw.polygon([(78, y + 11), (97, y + 1), (116, y + 11), (97, y + 21)], outline=NAVY)
            draw.line((78, y + 17, 97, y + 28, 116, y + 17), fill=NAVY, width=3)
        elif index == 1:
            draw.line((83, y + 4, 83, y + 31, 103, y + 31, 103, y + 13), fill=NAVY, width=3)
            for px, py in [(83, y + 4), (83, y + 31), (103, y + 13)]:
                draw.ellipse((px - 5, py - 5, px + 5, py + 5), outline=NAVY, width=3)
        else:
            points = [(97, y + 2), (103, y + 15), (118, y + 17), (107, y + 27), (110, y + 42),
                      (97, y + 34), (84, y + 42), (87, y + 27), (76, y + 17), (91, y + 15)]
            draw.polygon(points, outline=NAVY)
        label(155, y + 4, name, 23, serif=True)
        label(637, y + 4, str(value) if value is not None else "Unavailable", 20, serif=True, fill=EMERALD)

    # Language distribution is calculated from bytes reported by repository language endpoints.
    card((752, 673, 1498, 1004))
    draw.ellipse((789, 709, 805, 725), fill=EMERALD)
    label(827, 691, "Most used languages", 31, serif=True, bold=True)
    percentages = stats["language_percentages"]
    colors = [NAVY, EMERALD, "#69b984", "#a7d4b3"]
    bar_x, bar_y, bar_width = 790, 795, 650
    bar = Image.new("RGB", (bar_width, 48), IVORY)
    bar_draw = ImageDraw.Draw(bar)
    cursor = 0
    for percentage, color in zip(percentages, colors):
        width = round(bar_width * percentage / 100)
        if width:
            bar_draw.rectangle((cursor, 0, min(bar_width, cursor + width), 47), fill=color)
        cursor += width
    mask = Image.new("L", (bar_width, 48), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bar_width - 1, 47), 16, fill=255)
    image.paste(bar, (bar_x, bar_y), mask)
    legend = [(806, "Python"), (1005, "TypeScript"), (1210, "Java"), (1363, "Other")]
    for (x, name), percentage, color in zip(legend, percentages, colors):
        draw.ellipse((x - 10, 904, x + 10, 924), fill=color)
        value = f"{percentage}%" if stats["language_bytes"] else "—"
        label(x + 24, 894, f"{name} {value}", 16)

    label(40, 1044, f"Source: GitHub public API and contribution calendar · Updated {TODAY.isoformat()}", 14, fill=MUTED)
    image.save(OUTPUT_PNG, optimize=True)


if __name__ == "__main__":
    main()
