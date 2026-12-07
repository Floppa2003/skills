"""Earth + satellite orbit: a disk / limb or a turning globe, satellites, signal pulses, range circles, markers.

    from primitives.physics.orbit_globe import OrbitGlobe
    g = OrbitGlobe(radius=1.2, orbit=5.0)                 # to scale: Earth 6 378 km, a GPS orbit 26 560 km (x 4.16)
    self.play(g.intro()); self.play(g.satellite("s1", 40)); self.play(g.altitude(40, "20 200 km"))
    self.play(g.velocity("s1", "3.9 km/s")); self.play(g.orbit_move("s1", 60, run_time=3))
    lim = OrbitGlobe(center=[0, -10.5, 0], radius=7.5)    # limb view: only the top of the Earth is on screen
    self.play(lim.intro(), lim.receiver(90), *[lim.satellite(k, None, at=p) for k, p in sats.items()])
    self.play(lim.pulse("s1")); self.play(lim.ranges()); self.play(lim.grow_ranges(0.6, "+ the same error"))
    gl = OrbitGlobe(radius=2.2, grid=True)                # globe: meridians / parallels, spin() turns it
    self.play(gl.intro(), gl.station("a", 45, -70), gl.station("b", 50, 10)); self.play(gl.spin(60, run_time=4))

Geometry: angles in degrees, 0 = right, 90 = up (scene polar angle around `center`); a satellite sits on the orbit at
an angle or at any scene point (at=). Globe points: (lat, lon) in degrees, orthographic projection with the north
pole tilted towards the viewer by `tilt`; only the near side is drawn and markers on the far side hide.
Texts carry a halo. Range circles are drawn only outside the Earth, so the Earth's inside is a clean spot for labels.
Parts: .earth, .orbit, .grid, .sats[key], .rx (receiver), .rings[key] (range circles), .stations[key], .over (labels,
arrows, braces, paths). Colours: Earth / receiver = color
(sky), satellites / orbit / ranges = sat_color (orange); attention by the caller (C.yellow). Steps return animations;
nothing shows before it plays. A spinning globe: g.phase.add_updater(lambda m, dt: m.increment_value(3 * dt)) +
self.add(g.phase); steps keep the grid / station updaters running, and those take the Earth's opacity, so fading the
globe (FadeOut, fade_to) fades them too.

Source: new, for the GPS / relativity reference example (2026-11-12).
"""
from primitives.core.look import *


class OrbitGlobe(VGroup):
    def __init__(self, center=ORIGIN, radius=1.2, orbit=None, grid=False, tilt=20, color=C.sky, sat_color=C.orange,
                 fill=0.12):
        super().__init__()
        self.c, self.R, self.r, self.tilt, self.col, self.sc = np.array(center, float), radius, orbit, tilt, color, sat_color
        self.fill = fill
        self.phase = ValueTracker(0.0)
        self.earth = Circle(radius, color=color, stroke_width=3).set_fill(color, fill).move_to(self.c)
        self.orbit = DashedVMobject(Circle(orbit, color=sat_color, stroke_width=2.5), num_dashes=90).move_to(self.c) \
            if orbit else VGroup()
        self.grid = self._grid() if grid else VGroup()
        if grid:
            self.grid.add_updater(lambda m: m.become(self._grid()))
        self.sats, self.rings, self.stations, self.rx = {}, {}, {}, None
        self.bodies, self.marks, self.over = VGroup(), VGroup(), VGroup()
        self.add(self.earth, self.grid, self.orbit, self.marks, self.bodies, self.over)

    # ------------------------------------------------------------------------------------------- geometry
    def at(self, deg, r=None):
        """Scene point at polar angle deg (0 = right, 90 = up) and distance r from the centre (default: the orbit)."""
        a = np.radians(deg)
        return self.c + (self.r if r is None else r) * np.array([np.cos(a), np.sin(a), 0])

    def _proj(self, lat, lon):
        """(scene point, depth z > 0 = near side) of a globe point."""
        la, lo, t = np.radians(lat), np.radians(lon + self.phase.get_value()), np.radians(self.tilt)
        x, y0, z0 = np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)
        return self.c + self.R * np.array([x, y0 * np.cos(t) - z0 * np.sin(t), 0]), y0 * np.sin(t) + z0 * np.cos(t)

    def _curve(self, pts):
        """Near-side pieces of a sampled globe curve."""
        g, run = VGroup(), []
        for p, z in pts + [(None, -1)]:
            if z > 0:
                run.append(p)
            elif len(run) > 1:
                k = self.earth.get_stroke_opacity()                 # the grid fades with the Earth
                g.add(VMobject().set_points_as_corners(run).set_stroke(self.col, 1.5, 0.45 * k))
                run = []
            else:
                run = []
        return g

    def _grid(self):
        s = np.linspace(-180, 180, 73)
        mer = [self._curve([self._proj(la, lo) for la in np.linspace(-90, 90, 37)]) for lo in range(-180, 180, 30)]
        par = [self._curve([self._proj(la, lo) for lo in s]) for la in (-60, -30, 0, 30, 60)]
        return VGroup(*mer, *par)

    # ------------------------------------------------------------------------------------------- steps
    def intro(self, run_time=1.0):
        """Earth (+ grid), then the orbit."""
        return intro_step(self, FadeIn(self.earth), FadeIn(self.grid), Create(self.orbit), lag_ratio=0.3,
                          run_time=run_time)

    def _sat(self):
        body = Square(0.2).set_stroke(self.sc, 2).set_fill(self.sc, 1)
        wings = VGroup(*[Rectangle(width=0.26, height=0.1).set_stroke(self.sc, 1.5).set_fill(self.sc, 0.35)
                         .next_to(body, d, buff=0.04) for d in (LEFT, RIGHT)])
        return VGroup(body, wings)

    def satellite(self, key, deg, at=None, label=None, side=UP, run_time=0.6):
        """A satellite glyph on the orbit at angle deg (or at scene point at=), optional label beside it."""
        g = self._sat().move_to(self.at(deg) if at is None else np.array(at, float))
        if label:
            g.add(halo(T(label, FS.label, self.sc)).next_to(g, side, buff=0.15))
        self.sats[key] = g
        return step(self, into(self.bodies, FadeIn(g, scale=0.6), g), run_time=run_time)

    def receiver(self, deg, label=None, side=UP, run_time=0.5):
        """Receiver dot on the Earth's surface at angle deg (limb / disk views)."""
        self.rx = d = VGroup(Dot(self.at(deg, self.R), 0.11, color=self.col))
        if label:
            d.add(halo(T(label, FS.label, self.col)).next_to(d[0], side, buff=0.15))
        return step(self, into(self.bodies, FadeIn(d, scale=0.5), d), run_time=run_time)

    def pulse(self, key, to=None, color=None, path=True, run_time=1.2):
        """A dot flies from satellite `key` to the receiver (or scene point to); path=True leaves a thin dashed line."""
        a, b = self.sats[key][0].get_center(), self.rx[0].get_center() if to is None else np.array(to, float)
        col = color or self.sc
        dot = Dot(a, 0.09, color=col)
        anims = [transient(self.over, MoveAlongPath(dot, Line(a, b), rate_func=linear), dot)]
        if path:
            ln = DashedLine(a, b, dash_length=0.12, color=col, stroke_width=2)
            anims.append(into(self.marks, Create(ln, rate_func=linear), ln))
        return step(self, *anims, run_time=run_time)

    def _ring(self, o, r, color):
        """Dashed range circle around o, only the part outside the Earth (labels inside the Earth stay clean)."""
        a = np.linspace(0, TAU, 721)
        pts = o + r * np.c_[np.cos(a), np.sin(a), 0 * a]
        out = np.linalg.norm(pts - self.c, axis=1) > self.R
        if not out.all():                                   # start the walk inside the Earth: runs never wrap
            i = int(np.argmin(out))
            pts, out = np.roll(pts[:-1], -i, 0), np.roll(out[:-1], -i)
        g, run = VGroup(), []
        for p, keep in zip(list(pts) + [None], list(out) + [False]):
            if keep:
                run.append(p)
            elif len(run) > 1:
                arc = VMobject().set_points_smoothly(run)
                g.add(DashedVMobject(arc.set_stroke(color, 2.2), num_dashes=max(2, int(110 * len(run) / 720))))
                run = []
        return g

    def ranges(self, keys=None, extra=0.0, run_time=1.2):
        """Range circles (dashed, sat_color) centred on the satellites, through the receiver (+ extra radius)."""
        anims = []
        for k in keys or list(self.sats):
            o = self.sats[k][0].get_center()
            c = self.rings[k] = self._ring(o, np.linalg.norm(self.rx[0].get_center() - o) + extra, self.sc)
            anims.append(into(self.marks, Create(c), c))
        return step(self, *anims, run_time=run_time)

    def grow_ranges(self, extra, label=None, color=C.yellow, run_time=1.2):
        """Every range circle grows by the same `extra` (a common clock error); label= next to the receiver."""
        anims = []
        for k, c in self.rings.items():
            o = self.sats[k][0].get_center()
            anims.append(Transform(c, self._ring(o, np.linalg.norm(self.rx[0].get_center() - o) + extra, color)))
        if label:
            lab = halo(T(label, FS.label, color)).next_to(self.rx, DOWN, buff=0.25)
            anims.append(into(self.over, FadeIn(lab), lab))
        return step(self, *anims, run_time=run_time)

    def orbit_move(self, key, d_deg, run_time=2.0):
        """Satellite `key` moves d_deg along the orbit (its label rides along)."""
        g = self.sats[key]
        p0 = g[0].get_center() - self.c
        a0, rr = np.arctan2(p0[1], p0[0]), np.linalg.norm(p0)

        def upd(m, t):                                   # moves along the arc, the glyph and label stay upright
            a = a0 + np.radians(d_deg) * t
            m.shift(self.c + rr * np.array([np.cos(a), np.sin(a), 0]) - m[0].get_center())
        return step(self, UpdateFromAlphaFunc(g, upd, rate_func=linear), run_time=run_time)

    def altitude(self, deg, label, color=C.text, run_time=0.8):
        """Double arrow from the surface to the orbit at angle deg + label beside it."""
        a, b = self.at(deg, self.R), self.at(deg)
        ar = DoubleArrow(a, b, buff=0, stroke_width=2.5, color=color, tip_length=0.16)
        n = np.array([-np.sin(np.radians(deg)), np.cos(np.radians(deg)), 0])
        lab = T(label, FS.label, color)
        lab = halo(lab).move_to((a + b) / 2 + (0.15 + abs(n[0]) * lab.width / 2 + abs(n[1]) * lab.height / 2) * n)
        return step(self, into(self.over, AnimationGroup(GrowFromCenter(ar), FadeIn(lab)), ar, lab),
                    run_time=run_time)

    def velocity(self, key, label, length=1.0, color=None, run_time=0.7):
        """Tangent arrow (counter-clockwise) at satellite `key` + label at its tip."""
        p = self.sats[key][0].get_center()
        d = p - self.c
        t = np.array([-d[1], d[0], 0]) / np.linalg.norm(d)
        ar = Arrow(p, p + length * t, buff=0.12, stroke_width=3, color=color or self.sc, tip_length=0.18)
        lab = halo(T(label, FS.label, color or self.sc)).next_to(ar.get_end(), t + 0.3 * d / np.linalg.norm(d), buff=0.12)
        return step(self, into(self.over, AnimationGroup(GrowArrow(ar), FadeIn(lab)), ar, lab), run_time=run_time)

    def station(self, key, lat, lon, label=None, color=None, run_time=0.5):
        """A marker on the globe surface that turns with spin() (hidden on the far side)."""
        col = color or C.text
        d = Dot(radius=0.08, color=col)
        lab = T(label, FS.label, col) if label else None

        def upd(m):
            p, z = self._proj(lat, lon)
            m.move_to(p).set_opacity(self.earth.get_stroke_opacity() if z > 0 else 0.0)   # fades with the Earth
        d.add_updater(upd)
        upd(d)
        g = VGroup(d)
        if lab:                     # on a plate in the globe's own colour (grid lines pass under it), inside the disk
            box = Rectangle(width=lab.width + 0.12, height=lab.height + 0.1).set_stroke(width=0) \
                .set_fill(interpolate_color(ManimColor(C.bg), ManimColor(self.col), self.fill), 1)
            pl = VGroup(box, lab)

            def place(m):
                m.next_to(d, UP, buff=0.12)
                if max(np.linalg.norm(m.get_corner(c) - self.c) for c in (UL, UR)) > self.R - 0.05:
                    m.next_to(d, DOWN, buff=0.12)                    # near the upper limb: below the dot
                box.move_to(lab)
                m.set_opacity(d.get_fill_opacity())
            pl.add_updater(place)
            pl.update()
            g.add(pl)
        self.stations[key] = g
        return step(self, into(self.marks, FadeIn(g, scale=0.5), g), run_time=run_time)

    def spin(self, deg, run_time=3.0, rate_func=linear):
        """The globe turns eastwards by deg (grid and stations follow)."""
        return step(self, self.phase.animate(rate_func=rate_func).increment_value(deg), run_time=run_time)

    def wander(self, lat=84, lon=0, size=0.18, label=None, color=C.yellow, run_time=2.0):
        """A small wandering loop near the north pole (polar motion), drawn as it goes; label above
        its right end (clear of the limb)."""
        p0 = self._proj(lat, lon)[0] if self.grid else self.at(90, self.R * 0.95)
        t = np.linspace(0, 2 * PI * 1.6, 120)
        pts = [p0 + size * np.array([np.cos(a) * (1 + 0.15 * a), 0.6 * np.sin(a) * (1 + 0.15 * a), 0]) / 2.0
               for a in t]
        path = VMobject().set_points_smoothly(pts).set_stroke(color, 2.5)
        anims = [into(self.over, Create(path, rate_func=linear), path)]
        if label:
            lab = T(label, FS.label, color).next_to(path, UR, buff=0.12)        # above the limb: no outline through it
            anims.append(into(self.over, FadeIn(lab), lab))
        return step(self, *anims, run_time=run_time)

    def tag(self, text, point, side=RIGHT, color=C.text, size=FS.label, run_time=0.5):
        """A free label next to a scene point (joins .over)."""
        lab = halo(T(text, size, color)).next_to(np.array(point, float), side, buff=0.2)
        return step(self, into(self.over, FadeIn(lab), lab), run_time=run_time)

    def clear_over(self, run_time=0.5):
        """Fade out labels, arrows and paths (.over and .marks except stations)."""
        mobs = [*self.over, *[m for m in self.marks if m not in self.stations.values()]]
        return step(self, *[out(self.over if m in self.over else self.marks, m) for m in mobs], run_time=run_time) \
            if mobs else Wait(0.05)
