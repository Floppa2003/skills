"""Demo: 32 records merge level by level into a tree; the binary-counter view lights up; a lens walks down; a record opens."""
from primitives.diagrams.memory_tree import MemoryTree, cover
from vkit.style import *

PREVIEW = [5.3, 6.5, 10.5, 99]


class MemoryTreeDemo(Scene):
    def construct(self):
        mt = MemoryTree(32, id0=3936, kinds=["user", "answer", "tool_call", "tool_out"] * 8, y0=-3.0)
        self.play(mt.intro(), mt.records())
        self.play(mt.level(0), run_time=0.8)
        for k in range(1, 6):
            self.play(mt.level(k), run_time=0.6)
        self.play(mt.view(cover(32, 2, 3936)))
        self.wait(0.3)
        self.play(mt.view([]))
        for k in ["3936+32", "3952+16", "3960+8", "3960+2", "3961+1"]:
            self.play(mt.lens(k), run_time=0.6)
        self.play(mt.open("3961+1", "3961+1 | user: «now the same, but by hour, and label the axes»"))
        self.wait(0.6)
