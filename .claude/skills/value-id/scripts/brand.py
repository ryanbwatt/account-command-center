#!/usr/bin/env python3
"""Brand loader and python-pptx helpers shared by the deck builders (value-id, value-story).

Colors, fonts and logo come from config.local.json `brand` + `paths.brand_dir`;
anything missing falls back to a neutral palette and Calibri."""
import json
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = os.path.dirname(os.path.realpath(__file__))
DEFAULT_COLORS = {  # neutral defaults; override in config.local.json -> brand.colors (hex, no #)
    "primary": "1F5FAD",     # accent / title bar
    "light": "D6E4F5",       # cell headers
    "line": "BFBFBF",
    "dark": "2B2B2B",        # body text
    "muted": "595959",
    "background": "F5F6F8",
}


def load_brand():
    """Brand from $CC_DIR/config.local.json: brand.{colors,title_font,body_font} + paths.brand_dir
    (logo.png, optional template.pptx, optional fonts/). Anything missing falls back to neutral defaults."""
    root = os.environ.get("CC_DIR") or os.path.join(HERE, "..", "..", "..", "..")
    try:
        with open(os.path.join(root, "config.local.json")) as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    b = cfg.get("brand", {})
    d = os.path.expanduser(os.path.expandvars(cfg.get("paths", {}).get("brand_dir", "") or ""))
    found = lambda name: os.path.join(d, name) if d and os.path.isfile(os.path.join(d, name)) else None
    return {"colors": DEFAULT_COLORS | b.get("colors", {}),
            "title_font": b.get("title_font", "Calibri"), "body_font": b.get("body_font", "Calibri"),
            "logo": found("logo.png"), "template": found("template.pptx")}


BRAND = load_brand()
_c = {k: RGBColor.from_string(v.lstrip("#").upper()) for k, v in BRAND["colors"].items()}
NAVY = _c["primary"]
GREY = _c["light"]
LINE = _c["line"]
DARK = _c["dark"]
INK = DARK
MUTED = _c["muted"]
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BG = _c["background"]

FONT = BRAND["body_font"]
TITLE_FONT = BRAND["title_font"]
LOGO = BRAND["logo"]  # None -> no logo


def add_box(slide, x, y, w, h, fill=None, line=LINE):
    shp = slide.shapes.add_shape(1, x, y, w, h)
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.75)
    shp.shadow.inherit = False
    return shp


def set_run(run, size, bold=False, italic=False, color=DARK, title=False):
    run.font.name = TITLE_FONT if title else FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def text_box(slide, x, y, w, h, margin=0.06):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    m = Inches(margin)
    tf.margin_left = tf.margin_right = m
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    return tb, tf


