"""Ground heights from the game, for scripts that place things on the hills."""
import numpy as np


class Heights:
    def __init__(self, data):
        self.xs = np.array(data["xs"])
        self.zs = np.array(data["zs"])
        self.shape = (len(self.zs), len(self.xs))
        self.grid = self.layer(data["height"])

    def layer(self, values):
        return np.array(values, dtype=np.float32).reshape(self.shape)

    def at(self, x, z):
        fx = (x - self.xs[0]) / (self.xs[-1] - self.xs[0]) * (len(self.xs) - 1)
        fz = (z - self.zs[0]) / (self.zs[-1] - self.zs[0]) * (len(self.zs) - 1)
        i, j = int(np.clip(fx, 0, len(self.xs) - 2)), int(np.clip(fz, 0, len(self.zs) - 2))
        u, v = fx - i, fz - j
        g = self.grid
        return float((g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v)
