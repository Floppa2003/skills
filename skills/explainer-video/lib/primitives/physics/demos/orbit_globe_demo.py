"""Demo: the GPS orbit to scale (altitude, speed), then the limb view: four satellites ranging one receiver, the
range circles meeting, a common clock error growing them all; then a turning globe with two stations."""
from primitives.physics.orbit_globe import OrbitGlobe
from primitives.core.look import *

PREVIEW = [4.4, 9.6, 13.0, 99]


class OrbitGlobeDemo(Scene):
    def construct(self):
        g = OrbitGlobe(radius=0.75, orbit=3.1, center=[-2.0, -0.3, 0])
        self.play(g.intro())
        self.play(g.satellite("s", 35, label="satellite", side=RIGHT))
        self.play(g.orbit_move("s", 30, run_time=1.5))
        self.play(g.altitude(150, "20 200 km"), g.velocity("s", "3.9 km/s"))
        self.wait(0.3)
        self.play(FadeOut(g), run_time=0.5)

        lim = OrbitGlobe(center=[0, -10.0, 0], radius=7.6)
        pos = {"a": [-4.6, 2.6, 0], "b": [-1.5, 3.2, 0], "c": [1.8, 2.9, 0], "d": [4.8, 2.3, 0]}
        self.play(lim.intro(), lim.receiver(90, "receiver", side=DOWN))
        self.play(*[lim.satellite(k, None, at=p) for k, p in pos.items()])
        self.play(lim.pulse("a"), lim.pulse("b"), lim.pulse("c"), lim.pulse("d"))
        self.play(lim.ranges())
        self.play(lim.grow_ranges(0.5, "the same extra error on every range"))
        self.wait(0.3)
        self.play(FadeOut(lim), run_time=0.5)

        gl = OrbitGlobe(radius=2.3, grid=True, center=[0, -0.3, 0])
        self.play(gl.intro(), gl.station("a", 42, -71, "station 1"), gl.station("b", 49, 12, "station 2"))
        self.play(gl.spin(50, run_time=3))
        self.play(gl.wander(label="pole: a few metres"))
        self.wait(0.5)
