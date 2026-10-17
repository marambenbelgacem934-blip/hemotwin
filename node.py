"""Python port of the sensing-node logic (steps 1-9 of the firmware cycle)."""
import numpy as np
from dataclasses import dataclass, field

@dataclass
class Cfg:
    fever_delta: float = 0.6; clear_delta: float = 0.4; base_gate: float = 0.3
    ema: float = 0.3; base_a: float = 0.1
    fever_k: int = 6; clear_k: int = 6; base_min_n: int = 3
    lo: float = 28.0; hi: float = 42.0; jump: float = 2.0
    flat_n: int = 12; flat_std: float = 0.01

@dataclass
class Node:
    cfg: Cfg = field(default_factory=Cfg)
    baseline: np.ndarray = field(default_factory=lambda: np.zeros(24))
    base_n: np.ndarray = field(default_factory=lambda: np.zeros(24, int))
    ema: float = None; fever: bool = False; hot: int = 0; cool: int = 0
    last_good: float = None; hist: list = field(default_factory=list)

    def gate(self, x):
        c = self.cfg
        if not (c.lo <= x <= c.hi): return "poor"
        if self.last_good is not None and abs(x - self.last_good) > c.jump: return "poor"
        self.hist = (self.hist + [x])[-c.flat_n:]
        if len(self.hist) == c.flat_n and np.std(self.hist) < c.flat_std: return "poor"
        return "ok"

    def step(self, raw5, hour):
        """raw5: five raw readings; hour: 0-23. Returns a packet-like dict."""
        c = self.cfg
        x = float(np.median(raw5))
        if self.gate(x) == "poor":
            return dict(temp=x, baseline=np.nan, delta=np.nan, fever=self.fever, quality="poor")
        self.last_good = x
        self.ema = x if self.ema is None else (1 - c.ema) * self.ema + c.ema * x
        learning = self.base_n[hour] < c.base_min_n
        b = np.nan if learning else self.baseline[hour]
        d = 0.0 if learning else self.ema - b
        if not learning and d >= c.fever_delta: self.hot += 1; self.cool = 0
        elif d < c.clear_delta: self.cool += 1; self.hot = 0
        if not self.fever and self.hot >= c.fever_k: self.fever = True
        if self.fever and self.cool >= c.clear_k: self.fever = False
        if not self.fever and d < c.base_gate:
            if self.base_n[hour] == 0: self.baseline[hour] = self.ema
            else: self.baseline[hour] = (1 - c.base_a) * self.baseline[hour] + c.base_a * self.ema
            self.base_n[hour] += 1
        return dict(temp=self.ema, baseline=b, delta=d, fever=self.fever and not learning,
                    quality="learning" if learning else "good")

def trace(days, noise=0.08, circ=0.3, base=36.4, events=(), seed=0, dt_min=5):
    """events: (start_h, dur_h, delta_c). Returns time (h) and raw readings (n,5)."""
    rng = np.random.default_rng(seed)
    t = np.arange(0, days * 24, dt_min / 60.0)
    clean = base + circ * np.sin(2 * np.pi * (t - 6) / 24)
    for s, du, dc in events:
        clean = clean + dc * ((t >= s) & (t < s + du))
    raw = clean[:, None] + noise * rng.standard_normal((len(t), 5))
    return t, raw

def run(t, raw, cfg=None):
    n = Node(cfg or Cfg())
    return [n.step(raw[i], int(t[i]) % 24) for i in range(len(t))]
