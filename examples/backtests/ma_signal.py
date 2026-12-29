import pandas as pd


class SignalEngine:
    def generate(self, data_map):
        out = {}
        for code, df in data_map.items():
            close = df["close"]
            fast = close.rolling(50).mean()
            slow = close.rolling(200).mean()
            sig = (fast > slow).astype(float)
            sig[slow.isna()] = 0.0
            out[code] = sig
        return out
