"""Live plots. matplotlib is optional: without it, use the status lines."""

from collections import deque


class LivePlot:
    def __init__(self, seconds=300):
        import matplotlib.pyplot as plt
        self.plt = plt
        self.recs = deque(maxlen=seconds * 10)
        plt.ion()
        self.fig, self.axes = plt.subplots(4, 1, figsize=(9, 9), sharex=True)
        kv, ma, pr, ct = self.axes
        self.lines = [kv.plot([], [])[0], ma.plot([], [])[0],
                      pr.plot([], [], label="P1")[0], pr.plot([], [], label="P2")[0],
                      ct.plot([], [], label="neutron")[0], ct.plot([], [], label="GM")[0]]
        for ax, label in zip(self.axes, ("kV", "mA", "mTorr", "counts/s")):
            ax.set_ylabel(label)
        pr.set_yscale("log")
        pr.legend(loc="upper left")
        ct.legend(loc="upper left")
        ct.set_xlabel("controller time, s")
        self.open = True
        self.fig.canvas.mpl_connect("close_event", self._closed)
        self.interactive = plt.get_backend().lower() != "agg"
        if self.interactive:
            plt.show(block=False)

    def _closed(self, _event):
        self.open = False

    def add(self, rec):
        self.recs.append(rec)

    def draw(self):
        """Redraw. False once the window has been closed."""
        if not self.open:
            return False
        if self.recs:
            t = [r["t"] / 1000.0 for r in self.recs]
            nan = float("nan")
            for line, key in zip(self.lines, ("kv", "ma", "p1", "p2", "n_cps", "gm_cps")):
                line.set_data(t, [nan if r[key] is None else r[key] for r in self.recs])
            for ax in self.axes:
                ax.relim()
                ax.autoscale_view()
            self.axes[0].set_title(f"{self.recs[-1]['state']}  fault: {self.recs[-1]['fault']}")
        self.fig.canvas.draw_idle()
        self.fig.canvas.flush_events()
        return True
