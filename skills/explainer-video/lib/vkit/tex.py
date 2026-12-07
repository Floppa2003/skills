r"""Manim TeX template that also handles Cyrillic (Computer Modern look, consistent with CMU Serif in Text()).

Set globally by vkit.style (config.tex_template = TEMPLATE), so M()/MathTex/Tex and axis numbers all use it.
latex -> .dvi -> dvisvgm. Cyrillic text via T2A + cm-super (CMU Serif is built from the same LH design); math is
untouched Computer Modern, identical to manim's default. mathtext makes bare Cyrillic in math (x_{мин}) render
upright instead of being silently dropped; multi-word phrases still need \text{} for spaces.
Manim's default template fails on any Cyrillic ("Unicode character ... not set up for use with LaTeX").
For other scripts (Greek text, CJK) extend the preamble (e.g. xelatex + fontspec, output_format=".xdv").
"""
from manim import TexTemplate

TEMPLATE = TexTemplate(
    tex_compiler="latex",
    output_format=".dvi",
    description="Latin + Cyrillic (T2A, cm-super, mathtext) + amsmath",
    preamble=r"""
\usepackage{mathtext}
\usepackage[T2A]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage[russian,english]{babel}
\usepackage{amsmath}
\usepackage{amssymb}
""",
)
