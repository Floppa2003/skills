"""Download Lucide icons (https://lucide.dev/icons, ISC licence) into vkit/icons in the format icon() expects:
white stroke + an invisible 24x24 frame rect as the first element (keeps every icon at the same optical size).

    python tools/get_icons.py flask-conical cpu database
"""
import re, sys, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vkit.config import ICONS

for name in sys.argv[1:]:
    svg = urllib.request.urlopen(f"https://unpkg.com/lucide-static@latest/icons/{name}.svg", timeout=60).read().decode()
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).replace('stroke="currentColor"', 'stroke="#FFFFFF"')
    svg = re.sub(r"(<svg[^>]*>)", r'\1\n  <rect id="frame" x="0" y="0" width="24" height="24" fill="none" stroke="none"/>', svg, count=1)
    (ICONS / f"{name}.svg").write_text(svg.strip() + "\n")
    print(ICONS / f"{name}.svg")
