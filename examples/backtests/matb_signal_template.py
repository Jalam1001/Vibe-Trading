import pandas as pd

STOCK = "__STOCK__"
TBILL = "BIL.US"


class SignalEngine:
    def generate(self, data_map):
        s = data_map[STOCK]["close"]
        fast = s.rolling(50).mean()
        slow = s.rolling(200).mean()
        sig = (fast > slow).astype(float)
        sig[slow.isna()] = 0.0
        out = {STOCK: sig}
        bil_index = data_map[TBILL].index
        # BIL weight = 1 when the stock signal is 0, using the latest stock signal known at that date
        aligned = sig.reindex(sig.index.union(bil_index)).ffill().reindex(bil_index).fillna(0.0)
        out[TBILL] = 1.0 - aligned
        return out
