# BTC Ledger bot: early dip entry, wide stops, few trades.
#
# Strategy in one paragraph: wait 6 hours for indicator warm-up, then buy
# an asset when it is not extended above its 24-candle (6h) mean and shows a
# small uptick or sits below that mean -- i.e. buy the early drift, not the
# top. Hold with a 3% stop-loss from the fill price and a 5% trailing stop
# from the best close since entry. No take-profit target, no time stop, no
# forced buy: when no asset qualifies, the bot holds BTC. At most three
# positions, 25% of total holdings each, one 12-step cooldown after an exit.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON line in per 15-minute candle,
# exactly one JSON decision out before the next line, stdin until EOF.
# Prices are exact integer strings in pBTC; all accounting below is integer
# math mirroring the house engine (fills at the next candle's open, 0.3% fee,
# spend = floor(E * pct / 100)). Signals use float log-prices only; there is
# no randomness, no clock, no network, so two runs agree on every line.

import json
import math
import sys

STEP_MS = 15 * 60_000
ASSETS = ("ETH", "SOL", "RAY")

WARMUP = 24          # candles of history before the first buy (6 hours)
BUY_PCT = 25         # % of total holdings per entry
MAX_POSITIONS = 3
STOP_LOSS = 0.03     # sell when close is 3% below the fill price
TRAIL = 0.05         # sell when close is 5% below the best close since entry
CAP = 0.005          # do not chase: close must be within 0.5% above the 6h mean
COOLDOWN = 12        # steps to wait after an exit before re-entering an asset
DD_GUARD = 0.03      # do not open new trades while equity is 3% off its peak
HOLD = {"action": "hold"}


def value(qty, price):
    return qty * price // 10**12


class Bot:
    def __init__(self):
        self.btc = 10**12
        self.qty = {a: 0 for a in ASSETS}
        self.last_close = {a: None for a in ASSETS}
        self.closes = {a: [] for a in ASSETS}
        self.pending = {}   # asset -> ("buy", spend, t) | ("sell", qty, t)
        self.entry = {a: None for a in ASSETS}   # asset -> (fill_open, step)
        self.best = {a: 0 for a in ASSETS}       # best close since entry
        self.cool_until = {a: -1 for a in ASSETS}
        self.t0 = None
        self.peak_equity = 10**12

    def equity(self):
        total = self.btc
        for a in ASSETS:
            if self.last_close[a] is not None:
                total += value(self.qty[a], self.last_close[a])
        return total

    def apply_pending(self, asset, t, open_, close):
        """A pending order fills at this candle's open when this is the very
        next step after the deciding line; a later line means it was rejected."""
        order = self.pending.pop(asset, None)
        if order is None:
            return
        side, amount, decided_t = order
        if t != decided_t + STEP_MS:
            return  # missed the next candle: rejected, nothing changed
        step = (t - self.t0) // STEP_MS
        if side == "buy":
            qty = (amount * 9970 // 10000) * 10**12 // open_
            if qty > 0:
                self.btc -= amount
                self.qty[asset] += qty
                self.entry[asset] = (open_, step)
                self.best[asset] = close
        else:
            proceeds = value(amount, open_) * 9970 // 10000
            self.btc += proceeds
            self.qty[asset] -= amount
            if self.qty[asset] <= 0:
                self.qty[asset] = 0
                if self.entry[asset] is not None:
                    self.cool_until[asset] = step + COOLDOWN
                    self.entry[asset] = None

    def decide(self, asset, t, open_, close):
        step = (t - self.t0) // STEP_MS
        self.last_close[asset] = close
        self.closes[asset].append(close)
        if self.qty[asset] > 0 and self.entry[asset] is not None:
            self.best[asset] = max(self.best[asset], close)

        xs = self.closes[asset]
        if len(xs) < WARMUP + 2:
            return HOLD
        logs = [math.log(x) for x in xs]
        mean24 = sum(logs[-24:]) / 24
        window = logs[-48:]
        mean48 = sum(window) / len(window)
        var = sum((x - mean48) ** 2 for x in window) / len(window)
        sd48 = math.sqrt(var) if var > 0 else 1e-9
        z48 = (logs[-1] - mean48) / sd48

        total = self.equity()
        if total > self.peak_equity:
            self.peak_equity = total

        if self.qty[asset] > 0 and self.entry[asset] is not None:
            fill_open, _ = self.entry[asset]
            ret = close / fill_open - 1.0
            giveback = self.best[asset] / close - 1.0
            if ret <= -STOP_LOSS or giveback >= TRAIL or z48 >= 99.0:
                amount = total * 10**12 // close
                if amount >= self.qty[asset]:
                    amount = self.qty[asset]
                if amount > 0:
                    self.pending[asset] = ("sell", amount, t)
                    return {"action": "sell", "pct": 100}
            return HOLD

        # Not holding this asset: consider an entry.
        if step < self.cool_until[asset]:
            return HOLD
        if total < self.peak_equity * (1.0 - DD_GUARD):
            return HOLD
        held = sum(1 for a in ASSETS if self.qty[a] > 0)
        if held >= MAX_POSITIONS:
            return HOLD
        near_mean = logs[-1] <= mean24 + math.log(1.0 + CAP)
        bouncing = logs[-1] > logs[-2] or logs[-1] < mean24
        if near_mean and bouncing:
            spend = total * BUY_PCT // 100
            reserved = sum(v[1] for v in self.pending.values() if v[0] == "buy")
            if spend > 0 and spend <= self.btc - reserved:
                self.pending[asset] = ("buy", spend, t)
                return {"action": "buy", "pct": BUY_PCT}
        return HOLD


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        action = HOLD
        try:
            candle = json.loads(line)
        except (ValueError, RecursionError):
            candle = None
        if isinstance(candle, dict):
            asset = candle.get("asset")
            t = candle.get("t")
            open_ = candle.get("open")
            close = candle.get("close")
            ok = (
                isinstance(asset, str)
                and asset in ASSETS
                and type(t) is int
                and isinstance(open_, str)
                and open_.isascii()
                and open_.isdigit()
                and len(open_) <= 20
                and isinstance(close, str)
                and close.isascii()
                and close.isdigit()
                and len(close) <= 20
            )
            if ok:
                if bot.t0 is None:
                    bot.t0 = t
                o, c = int(open_), int(close)
                bot.apply_pending(asset, t, o, c)
                action = bot.decide(asset, t, o, c)
        out.write(json.dumps(action, separators=(",", ":")) + "\n")
        out.flush()


main()
