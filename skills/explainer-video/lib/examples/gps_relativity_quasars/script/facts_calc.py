"""Computed rows of facts.md (calc):   python3 script/facts_calc.py"""
from math import pi, sqrt

GM, c, R, a = 3.986004418e14, 299792458.0, 6378137.0, 26561.75e3      # WGS-84; a: GPS semi-major axis (Ashby)
PHI0, DAY, SID = -6.96927e-10, 86400.0, 86164.0905                       # geoid potential / c^2 (Ashby); s
v, T = sqrt(GM / a), 2 * pi * sqrt(a ** 3 / GM)
sr, gr = -v * v / 2 / c ** 2, -PHI0 - GM / a / c ** 2
simple = GM / c ** 2 * (1 / R - 1 / a)
us = lambda f: f * DAY * 1e6
print(f"altitude {(a - R) / 1e3:.0f} km, speed {v / 1e3:.3f} km/s, period {int(T // 3600)} h {T % 3600 / 60:.1f} min")
print(f"SR {sr:.3e} = {us(sr):+.2f} us/day; GR {gr:.3e} = {us(gr):+.2f} us/day (simple formula {us(simple):+.2f})")
print(f"net {sr + gr:.4e} = {us(sr + gr):+.2f} us/day; light in that time {c * us(sr + gr) * 1e-9:.2f} km, a week "
      f"{7 * c * us(sr + gr) * 1e-9:.0f} km; ratio GR/SR {gr / -sr:.1f}")
print(f"10.23 MHz x (1 - {sr + gr:.4e}) = {10.23 * (1 - (sr + gr)):.11f} MHz, lowered by {10.23e6 * (sr + gr):.4f} Hz")
print(f"1 us = {c * 1e-6:.1f} m, 1 ns = {c * 1e-7:.1f} cm, equator {2 * pi * R / SID:.1f} m/s -> 1 ms = "
      f"{2 * pi * R / SID * 1e-3:.2f} m, 1 ps = {c * 1e-9:.2f} mm")
PREC = 50.29 / 3600 * pi / 180                                          # general precession, rad per year
yr = us(sr + gr) * 365.25 * 1e-6                                        # s per year
print(f"precession 50.3\"/yr x R = {PREC * R / 1e3:.2f} km (the axis direction itself moves 50.3\" x sin 23.44 = "
      f"{50.29 * 0.3978:.1f}\"/yr); clock drift {us(sr + gr):.2f} us/day x 365.25 = {yr * 1e3:.1f} ms/yr, "
      f"light in that time {c * yr / 1e3:.0f} km")
