#!/usr/bin/env python3
"""Renders quine.blood to quine.png: logo red on black. Needs rsvg-convert."""
import subprocess
from html import escape

CW, CH, PAD = 12, 24, 120   # cell size matches the 1:2 cell build.py assumes

lines = open("quine.blood").read().strip("\n").splitlines()
width = max(map(len, lines)) * CW + 2 * PAD
height = len(lines) * CH + 2 * PAD
# Placing characters one by one keeps the shape whatever the font's advance width.
chars = "".join(
    f'<text x="{PAD + (x + .5) * CW}" y="{PAD + (y + .74) * CH}">{escape(c)}</text>'
    for y, line in enumerate(lines) for x, c in enumerate(line) if c != " ")
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" fill="#000"/>
<g fill="#dc1f3a" font-family="Menlo, monospace" font-size="19" text-anchor="middle">{chars}</g></svg>'''
subprocess.run(["rsvg-convert", "--zoom", "2", "-o", "quine.png"], input=svg.encode(), check=True)
