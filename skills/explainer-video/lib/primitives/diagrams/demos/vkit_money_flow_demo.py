"""Who pays whom: nodes (icon in a ring) and translucent streams (width = amount) with coins flowing; merging flows.

    from vkit.diagrams import MoneyFlow
    mf = MoneyFlow(nodes, flows)            # spec format: see the MoneyFlow docstring
    self.play(mf.intro()); self.play(mf.flow("pay")); self.play(mf.note("vendor", "margin 45 %")); self.play(mf.flow("tax"))

Source: vkit/diagrams.py (MoneyFlow), from the order-matching film kit.
"""
from vkit.diagrams import *
from vkit.charts import kusd

PREVIEW = [3.0, 99]


class VkitMoneyFlowDemo(Scene):
    def construct(self):
        nodes = {"users": dict(icon="crowd", label="users", color=C.sand, pos=(-4.75, 1.45)),
                 "vendor": dict(icon="office", label="vendor", color=C.sky, pos=(0, 1.45)),
                 "cloud": dict(icon="tower", label="cloud", sub="GPU hours", color=C.orange, pos=(4.75, 1.45)),
                 "tax": dict(icon="bank", label="state", color=C.text, pos=(0, -2.35)),
                 "j": dict(pos=(0, -1.05))}
        flows = {"pay": dict(src="users", dst="vendor", amount=208e3, label=kusd(208e3), sub="subscriptions"),
                 "gpu": dict(src="vendor", dst="cloud", amount=113e3, label=kusd(113e3)),
                 "tax": dict(src=("users", "vendor", "cloud"), amount=(26e3, 48e3, 22e3), via="j", dst="tax",
                             label="taxes\n" + kusd(96e3))}
        mf = MoneyFlow(nodes, flows)
        self.play(mf.intro())
        self.play(mf.flow("pay"))
        self.play(mf.note("vendor", "margin 45%"))
        self.play(mf.flow("gpu"))
        self.play(mf.flow("tax"))
        self.wait(0.5)
