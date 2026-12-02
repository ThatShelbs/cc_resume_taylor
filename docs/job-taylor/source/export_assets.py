"""Export the self-contained Job Taylor brand proposal using the repo's local fonts."""

import base64
import io
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image
from playwright.sync_api import sync_playwright

KIT = Path(__file__).resolve().parents[1]
FONTS = KIT.parents[1] / "frontend" / "dist" / "assets"
SPRUCE = "#101E27"
PAPER = "#F7F5EF"
TEAL = "#14665F"
SEA = "#76D8BB"
BRASS = "#E9B96D"
ICON_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def mark(*, tile=True, small=False, mono=False):
    needle, thread = (SPRUCE, SPRUCE) if mono else (BRASS, SEA)
    if small:
        loop = "M64 29C48 22 17 34 17 55c0 14 14 21 29 15 8-3 12-8 16-12"
        stroke = 7.5
        eye = "M65 20c-3.5-2-8 2-12 8s-4 10-1 12 8-2 12-8 4-10 1-12Z"
    else:
        loop = "M64 27C47 20 16 33 17 54c0 13 13 20 26 17 9-2 16-8 21-14"
        stroke = 5
        eye = "M65 20c-2.5-1.8-6.5 1.5-10 7-3.6 5.4-4.1 9.4-1.6 11.1 2.5 1.8 6.5-1.5 10-7 3.6-5.4 4.1-9.4 1.6-11.1Z"
    box = f'<rect width="96" height="96" rx="22" fill="{SPRUCE}"/>' if tile else ""
    glint = "" if small else f'<path fill="{needle}" d="M77 47q0 7 7 8-7 1-7 8-1-7-8-8 7-1 8-8Z"/>'
    return f"""{box}
<path d="{loop}" fill="none" stroke="{thread}" stroke-width="{stroke}" stroke-linecap="round"/>
<path fill="{needle}" fill-rule="evenodd" d="M68 14c-6-4-13 1-19 10-4 6-5 11-4 15L25 81c-1 2 .5 3 2 1.5l31-37c5-2.5 9-7 13-13 5-8 4-15-3-18.5Z {eye}"/>
<path d="M61 26c3 .6 6.5 2.4 9 4.8" fill="none" stroke="{thread}" stroke-width="{stroke}" stroke-linecap="round"/>
{glint}"""


def svg(path, width, height, content, title):
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">\n'
        f"<title>{title}</title>\n{content}\n</svg>\n",
        encoding="utf-8",
    )


def word(font_name, value, weight, size, tracking):
    with TTFont(next(FONTS.glob(font_name))) as font:
        glyph_set = font.getGlyphSet(location={"wght": weight})
        cmap = font.getBestCmap()
        scale = size / font["head"].unitsPerEm
        x = 0.0
        paths = []
        for char in value:
            glyph = glyph_set[cmap[ord(char)]]
            pen = SVGPathPen(glyph_set, ntos=lambda number: f"{number:.2f}".rstrip("0").rstrip("."))
            glyph.draw(pen)
            paths.append(f'<path transform="translate({x:.2f})" d="{pen.getCommands()}"/>')
            x += glyph.width + tracking / scale
        return f'<g transform="scale({scale:.7f} {-scale:.7f})">{"".join(paths)}</g>', x * scale - tracking


def create_vectors():
    logos, icons = KIT / "logos", KIT / "icons"
    job, job_width = word("inter-latin-wght-normal-*.woff2", "Job", 650, 72, -3.3)
    taylor, taylor_width = word("fraunces-latin-wght-italic-*.woff2", "Taylor", 600, 76, -2.2)
    width = job_width + 13 + taylor_width

    def wordmark(x, y, first, second):
        return (
            f'<g transform="translate({x:.2f} {y})" fill="{first}">{job}'
            f'<g transform="translate({job_width + 13:.2f})" fill="{second}">{taylor}</g></g>'
        )

    for variant, first, second in [
        ("primary", SPRUCE, TEAL), ("reverse", PAPER, SEA), ("mono", SPRUCE, SPRUCE)
    ]:
        svg(
            logos / f"lockup-{variant}.svg", round(115 + width + 8), 104,
            f'<g transform="translate(0 4)">{mark(tile=variant != "mono", mono=variant == "mono")}</g>'
            f"{wordmark(115, 71, first, second)}", "Job Taylor",
        )
    svg(
        logos / "lockup-stacked.svg", 360, 248,
        f'<g transform="translate(120 8) scale(1.25)">{mark()}</g>'
        f"{wordmark((360 - width) / 2, 211, SPRUCE, TEAL)}", "Job Taylor",
    )
    svg(logos / "mark.svg", 96, 96, mark(tile=False), "Job Taylor threaded needle")
    svg(icons / "app-icon.svg", 96, 96, mark(), "Job Taylor")
    svg(icons / "favicon.svg", 96, 96, mark(small=True), "Job Taylor")


def open_browser(runtime):
    for channel in ("msedge", "chrome"):
        try:
            return runtime.chromium.launch(channel=channel)
        except Exception:
            continue
    return runtime.chromium.launch()


def svg_image(page, path, width, height, *, background=None):
    page.set_viewport_size({"width": width, "height": height})
    page.goto("about:blank")
    # An HTML image gets an explicit box so all SVG renderers receive the same dimensions.
    suffix = f"background:{background};" if background else ""
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    page.set_content(
        f'<body style="margin:0;{suffix}"><img src="data:image/svg+xml;base64,{payload}" '
        f'width="{width}" height="{height}" style="display:block" alt=""></body>'
    )
    page.locator("img").evaluate("(image) => image.decode()")
    return Image.open(io.BytesIO(page.screenshot(omit_background=background is None))).convert("RGBA")


def render_icons(page):
    icons = KIT / "icons"
    standard, small = icons / "app-icon.svg", icons / "favicon.svg"
    for size in (192, 512, 180):
        name = "apple-touch-icon.png" if size == 180 else f"app-icon-{size}.png"
        svg_image(page, standard, size, size, background=SPRUCE).convert("RGB").save(icons / name)
    for size in (16, 32):
        svg_image(page, small, size, size).save(icons / f"favicon-{size}.png")
    svg_image(page, small, 48, 48).save(icons / "favicon.ico", sizes=ICON_SIZES[:4])
    desktop = svg_image(page, standard, 256, 256)
    alternates = [
        svg_image(page, small if size <= 32 else standard, size, size)
        for size, _ in ICON_SIZES[:-1]
    ]
    desktop.save(icons / "job-taylor.ico", sizes=ICON_SIZES, append_images=alternates)


def render_lockups(page):
    for name in ("primary", "reverse", "stacked"):
        vector = KIT / "logos" / f"lockup-{name}.svg"
        viewbox = vector.read_text(encoding="utf-8").split('viewBox="0 0 ')[1].split('"')[0]
        width, height = map(int, viewbox.split())
        svg_image(page, vector, width * 4, height * 4).save(vector.with_suffix(".png"))


def screenshot(page, path, width, height, output, format_name=None):
    page.set_viewport_size({"width": width, "height": height})
    url = path.as_uri() + (f"?format={format_name}" if format_name else "")
    page.goto(url)
    page.evaluate("document.fonts.ready")
    page.screenshot(path=str(output), full_page=True, animations="disabled")


def main():
    for name in ("logos", "icons", "banners"):
        (KIT / name).mkdir(exist_ok=True)
    create_vectors()
    with sync_playwright() as runtime, open_browser(runtime) as browser:
        page = browser.new_page()
        render_icons(page)
        render_lockups(page)
        template = KIT / "source" / "banner.html"
        for name, mode, width, height in [
            ("readme-banner", "readme", 1600, 500),
            ("social-preview", "social", 1280, 640),
            ("launch-square", "square", 1080, 1080),
        ]:
            screenshot(page, template, width, height, KIT / "banners" / f"{name}.png", mode)
        screenshot(page, KIT / "one-page.html", 920, 650, KIT / "one-page.png")
        screenshot(page, KIT / "palette.html", 1120, 555, KIT / "palette.png")


if __name__ == "__main__":
    main()

