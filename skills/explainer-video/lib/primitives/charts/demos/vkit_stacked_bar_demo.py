"""100 % horizontal stacked bar filled segment by segment; labels inside when they fit, else a staircase below.

    from vkit.charts import stacked_bar
    sb = stacked_bar([58.5, 22.1, 9.4, 6.1, 2.3, 1.6], ["compute", "network", "disk", "queue", "retries", "other"],
                     [C.blue, C.orange, C.sand, C.grey, C.purple, C.faint])
    self.play(sb.intro()); self.play(sb.fill(0)); ...; self.play(sb.fill_all())

Source: vkit/charts.py (StackedBar, stacked_bar), from the order-matching film kit.
"""
from vkit.charts import *


class VkitStackedBarDemo(Scene):
    def construct(self):
        sb = stacked_bar([58.5, 22.1, 9.4, 6.1, 2.3, 1.6], ["compute", "network", "disk", "queue", "retries", "other"],
                         [C.blue, C.orange, C.sand, C.grey, C.purple, C.faint])
        self.play(sb.intro())
        for i in range(3):
            self.play(sb.fill(i, run_time=0.5))
        self.play(sb.fill_all(run_time=1.5))
        self.wait(0.5)
