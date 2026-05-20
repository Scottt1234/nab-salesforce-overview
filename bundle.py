#!/usr/bin/env python3
"""
Bundle nab-salesforce-overview.html into a single self-contained file.
- Inlines tokens.css, components.css, animation.css, animation.js
- Base64-encodes only the font weights actually used (Regular/Semibold/Bold + AvantGarde Demi)
- Drops all unused font variants (Thin/Light/Book/Italic/Trailhead) and .woff/.ttf/.otf fallbacks
- Inlines referenced SVGs (Salesforce logo, Financial Services icon) as data URIs
"""
import base64
import re
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "nab-salesforce-overview.html"
OUT = ROOT / "nab-salesforce-overview.standalone.html"

# Fonts we keep (everything else is dropped)
KEEP_FONTS = {
    "SalesforceSans-Regular.woff2",
    "SalesforceSans-Semibold.woff2",
    "SalesforceSans-Bold.woff2",
    "AvantGardeForSalesforceW05-Dm.woff2",
}

# ── Read source files ────────────────────────────────────────────
html = SRC.read_text()
tokens = (ROOT / "tokens.css").read_text()
components = (ROOT / "components.css").read_text()
animation_css = (ROOT / "animation.css").read_text()
animation_js = (ROOT / "animation.js").read_text()

# ── Slim tokens.css: drop @font-face blocks for unused fonts, ────
#    and inline the kept ones as data: URLs (woff2 only).
def replace_fontface(match):
    block = match.group(0)
    # Find all url('...') references in this @font-face
    urls = re.findall(r"url\('([^']+)'\)", block)
    woff2 = [u for u in urls if u.endswith(".woff2")]
    if not woff2:
        return ""  # @font-face with no woff2 — drop it
    fname = Path(woff2[0]).name
    if fname not in KEEP_FONTS:
        return ""  # font weight not used in page — drop entirely
    font_path = ROOT / woff2[0]
    if not font_path.exists():
        return ""
    b64 = base64.b64encode(font_path.read_bytes()).decode("ascii")
    data_uri = f"data:font/woff2;base64,{b64}"
    # Replace the entire `src: ...;` line with a single woff2 src
    new_src = f"  src: url('{data_uri}') format('woff2');"
    new_block = re.sub(
        r"src:[^;]+;",
        new_src,
        block,
        count=1,
        flags=re.DOTALL,
    )
    return new_block

tokens = re.sub(
    r"@font-face\s*\{[^}]*\}",
    replace_fontface,
    tokens,
    flags=re.DOTALL,
)

# Collapse multiple blank lines left behind
tokens = re.sub(r"\n{3,}", "\n\n", tokens)

# ── Inline SVGs as data URIs ─────────────────────────────────────
def svg_data_uri(path):
    raw = (ROOT / path).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"

svg_logo = svg_data_uri("assets/logos/Salesforce-Corporate-Logo-Cloud-RBG.svg")
svg_fsc = svg_data_uri("assets/icons/2d/Financial Services.svg")

html = html.replace(
    "assets/logos/Salesforce-Corporate-Logo-Cloud-RBG.svg",
    svg_logo,
)
html = html.replace(
    "assets/icons/2d/Financial Services.svg",
    svg_fsc,
)

# ── Replace external CSS/JS refs with inline blocks ─────────────
inline_styles = (
    "<style>\n/* tokens.css */\n" + tokens
    + "\n/* components.css */\n" + components
    + "\n/* animation.css */\n" + animation_css
    + "\n</style>"
)

html = re.sub(
    r'<link rel="stylesheet" href="tokens\.css" />\s*'
    r'<link rel="stylesheet" href="components\.css" />\s*'
    r'<link rel="stylesheet" href="animation\.css" />',
    inline_styles,
    html,
)

html = re.sub(
    r'<script src="animation\.js"></script>',
    "<script>\n" + animation_js + "\n</script>",
    html,
)

OUT.write_text(html)
print(f"Wrote {OUT}")
print(f"Size: {len(html.encode('utf-8')) / 1024:.1f} KB")
