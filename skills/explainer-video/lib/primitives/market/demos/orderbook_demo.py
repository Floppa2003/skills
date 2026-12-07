"""Demo: one venue reprices and our quote goes stale -> fast takers eat it; our bid is hit and re-quotes lower;
a crossed vs a locked book; one level eaten / cancelled / left + a ghost quote; big vs small tick on one mid line."""
from primitives.core.look import *
from primitives.market.orderbook import OrderBook

PREVIEW = [3.8, 10.6, 20.2, 99]
HEADS = ("bid", "ask")


def lv(p0, n, step, lots):
    """n levels from p0 going away by `step`, volumes from the list."""
    return [(round(p0 + i * step, 6), q) for i, q in zip(range(n), lots)]


class OrderBookDemo(Scene):
    def construct(self):
        # A. two venues: the leader jumps 2 ticks, our quote on the follower goes stale and is picked off
        h = heading("Two books: leader and follower")
        lead = OrderBook(lv(4.872, 4, -0.001, [900, 1400, 1100, 1700]), lv(4.873, 4, 0.001, [800, 1200, 1500, 1000]),
                        x=-3.4, top=2.3, width=5.0, row_h=0.36, color=C.orange, title="exchange A", heads=HEADS, pad=2)
        follow = OrderBook(lv(4.872, 4, -0.001, [700, 1100, 900, 1300]), lv(4.873, 4, 0.001, [600, 1000, 1200, 900]),
                        x=3.4, top=2.3, width=5.0, row_h=0.36, color=C.sky, title="exchange B", heads=HEADS, pad=2,
                        ours={"ask": (4.873, 300)}, us_label="us", max_lots=1700)
        self.play(FadeIn(h), lead.intro(), follow.intro())
        self.play(lead.reprice(2))
        self.play(follow.label("ask", 4.873, "stale quote", "across"))
        self.play(follow.eat("ask", 900, by="hidden", label="fast"))
        self.wait(0.4)
        self.play(FadeOut(VGroup(h, lead, follow)), run_time=0.5)

        # B. a sellers' wave: our bid is hit and re-quotes one level lower each time
        h = heading("A wave of sellers hits our bid")
        book = OrderBook(lv(4.874, 6, -0.001, [500, 900, 900, 700, 800, 600]), lv(4.875, 3, 0.001, [700, 900, 800]),
                         x=0, top=2.3, width=7.0, title="exchange B", heads=HEADS, ours={"bid": (4.874, 300)},
                         us_label="us", max_lots=1300)
        self.play(FadeIn(h), book.intro())
        for lots, p in zip([800, 1200, 300], [4.873, 4.872, None]):
            self.play(book.eat("bid", lots, run_time=1.0))
            if p is not None:
                self.play(book.quote("bid", p, 300, run_time=0.5))
        self.wait(0.4)
        self.play(FadeOut(VGroup(h, book)), run_time=0.5)

        # C. crossed exchange record vs locked feed: the state reads from the geometry
        h = heading("Exchange record vs our feed")
        rec = OrderBook(lv(4.865, 3, -0.001, [900, 700, 1100]), lv(4.795, 3, 0.001, [800, 1000, 600]), x=-3.5, top=2.3,
                        width=5.6, row_h=0.36, color=C.orange, title="exchange record", heads=HEADS, pad=1)
        feed = OrderBook(lv(4.809, 3, -0.001, [900, 700, 1100]), lv(4.809, 3, 0.001, [800, 1000, 600]), x=3.5, top=2.3,
                         width=5.6, row_h=0.36, color=C.orange, title="our feed", heads=HEADS, pad=1)
        self.play(FadeIn(h), rec.intro(), feed.intro())
        self.play(rec.label("bid", 4.865, "bid above ask: crossed", "below"),
                  feed.label("bid", 4.809, "bid = ask: locked", "below"))
        self.wait(0.6)
        self.play(FadeOut(VGroup(h, rec, feed)), run_time=0.5)

        # D. one level: eaten by the fastest, cancelled, what is left; then the quote we do not place
        h = heading("One level")
        one = OrderBook(lv(4.872, 3, -0.001, [1000, 900, 700]), lv(4.873, 3, 0.001, [800, 900, 1000]), x=0, top=2.3,
                        width=8.0, title="exchange B", heads=HEADS, ours={"bid": (4.872, 200)}, us_label="us",
                        max_lots=1200)
        self.play(FadeIn(h), one.intro())
        self.play(one.eat("bid", 310, by="hidden", label="fastest"))
        self.play(one.cancel("bid", 4.872, 610))
        self.play(one.mark("bid", 4.872, "10% left"))
        self.play(one.clear_tags(), one.ghost("bid", 4.871, "not placed for 10 ms"))
        self.wait(0.6)
        self.play(FadeOut(VGroup(h, one)), run_time=0.5)

        # E. big tick vs small tick on one bps scale and one mid-price line
        h = heading("Tick size: big vs small")
        big = OrderBook(lv(4.872, 3, -0.001, [900, 1200, 800]), lv(4.873, 3, 0.001, [700, 1000, 1100]), x=-3.5, top=2.3,
                       mid=-1.0, width=5.0, row_h=0.75, title="big tick")
        small = OrderBook(lv(1250.3, 25, -0.1, [300 + 37 * (i % 7) for i in range(25)]),
                       lv(1250.4, 25, 0.1, [280 + 41 * (i % 6) for i in range(25)]), x=3.5, top=2.3, mid=-1.0,
                       width=5.0, row_h=0.058, title="small tick", nd=1, tick=0.1)
        self.play(FadeIn(h), big.intro(), small.intro())
        self.wait(1.0)
