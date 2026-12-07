"""Demo: an order-book autoencoder scheme with captions; the latent is pointed out."""
from primitives.ml.autoencoder import Autoencoder
from vkit.diagrams import *

PREVIEW = [99]


class AutoencoderDemo(Scene):
    def construct(self):
        ae = Autoencoder(captions=("order book over time\n≤ 128 events or ≤ 1 s", "latent:\na few vectors",
                                   "reconstruction"))
        self.play(ae.intro())
        self.play(ae.captions_in())
        self.play(Indicate(ae.latent, 1.15, color=C.sky))
        self.wait(0.5)
