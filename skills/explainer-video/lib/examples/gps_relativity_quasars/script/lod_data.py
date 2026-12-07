"""Length of day from the IERS EOP 20 C04 series -> data/lod_monthly.csv (monthly mean excess over 86 400 s, ms) and
the yearly sums printed for facts.md (how far the Earth's turn drifts in a year, s and m at the equator).
    curl -sSLo eopc04.txt https://hpiers.obspm.fr/iers/eop/eopc04/eopc04.1962-now      (public, ~5 MB)
    python3 script/lod_data.py eopc04.txt"""
import sys
from math import pi

R, SID = 6378137.0, 86164.0905
rows = [l.split() for l in open(sys.argv[1]) if l[:1].isdigit()]
month, year = {}, {}
for r in rows:
    y, m, lod = int(r[0]), int(r[1]), float(r[12])            # LOD(s): excess of the day over 86 400 s
    month.setdefault((y, m), []).append(lod)
    year.setdefault(y, []).append(lod)
with open("data/lod_monthly.csv", "w") as f:
    f.write("year_frac,lod_ms\n")
    for (y, m), v in sorted(month.items()):
        if len(v) >= 28:                                         # complete months only
            f.write(f"{y + (m - 0.5) / 12:.3f},{1e3 * sum(v) / len(v):.3f}\n")
v = 2 * pi * R / SID
for y, d in sorted(year.items()):
    if len(d) >= 365:
        print(f"{y}: Earth's turn drifts {sum(d):+.3f} s = {sum(d) * v:+5.0f} m at the equator; "
              f"daily LOD {1e3 * min(d):+.2f} .. {1e3 * max(d):+.2f} ms")
