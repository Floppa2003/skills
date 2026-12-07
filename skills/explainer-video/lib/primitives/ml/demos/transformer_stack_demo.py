"""Demo: a word-token transformer assembles and shows causal attention; a book-token one mirrors and averages."""
from primitives.ml.transformer_stack import TransformerStack, transformer_icon
from vkit.diagrams import *

PREVIEW = [2.8, 6.8, 12.1, 99]


class TransformerStackDemo(Scene):
    def construct(self):
        net = TransformerStack(["The", "cat", "sat", "on", "the", "warm", "mat", "and"], layer_text="attention + MLP",
                               out_text="next token", glyph=None)
        self.play(net.assemble(run_time=3))
        self.play(net.dims(["6 layers", "width 256", "8 heads", "5M parameters"]))
        self.play(net.causal(5))
        self.wait(0.6)
        self.play(FadeOut(net))
        net = TransformerStack(10, out_text="prediction")
        icon_ = transformer_icon(1.4).to_corner(UR, buff=0.6)
        self.play(net.assemble(run_time=2.5), FadeIn(icon_))
        self.play(net.mirror("mirrored input"))
        self.play(net.average("average"))
        self.wait(0.5)
