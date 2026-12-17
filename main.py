"""Cash-default washout buyer for hourly Solana bars (bars-replay/v1).

Idea, measured on the dev window rather than assumed: hourly Solana
names mean-revert after a deep 24h washout, while chasing strength
pays the round-trip cost (fee + slippage + pool impact) and then
reverts. So the bot mostly holds cash, keeps a small majors probe so
a rally from bar zero is not missed entirely, and only deploys real
size (24% slices, the weight cap is 25%) into names down at least 5%
over the trailing 24 bars whose latest bar has stopped falling.
Exits are mechanical: +2.5% take-profit, -6% stop, 24-bar time stop,
then a 4-bar cooldown before the same name can be re-bought. No new
buys after bar 60 so a late entry is not force-flattened at the end
of a 72-bar final window before it can bounce.

Deterministic: no clock, no randomness, no environment reads; the
same bars always produce the same orders. Standard library only.
"""

import json
import sys

MAJORS = ("SOL", "WETH", "JITOSOL")
PROBE_TOTAL = 0.12          # split across the majors on bar zero
DIP_DROP = -0.05            # trailing-24-bar fall that counts as a washout
STAB_LAST = -0.006          # latest bar must not still be falling hard
SLICE = 0.24                # per-name size, just under the 25% weight cap
MAX_POSITIONS = 6
TAKE_PROFIT = 0.025
STOP_LOSS = -0.06
MAX_HOLD = 24
COOLDOWN = 4
LAST_BUY_BAR = 60
SLIPPAGE_BPS = 300          # generous bound; impact is priced by the pool


class Bot:
    def __init__(self, hello):
        self.symbols = [s["symbol"] for s in hello["symbols"]]
        self.scale = {s["symbol"]: (s["qty_scale"], s["price_scale"])
                      for s in hello["symbols"]}
        self.quote_scale = hello["capital"]["quote_scale"]
        self.warmup = hello.get("warmup_bars", 0)
        self.closes = {s: [] for s in self.symbols}
        self.entry_px = {}    # symbol -> average fill price (float, scaled)
        self.since = {}       # symbol -> bar index of first fill seen
        self.cool_until = {}
        self.seq = -1
        self.order_no = 0

    def _ret(self, sym, bars):
        hist = self.closes[sym]
        if len(hist) < 2:
            return 0.0
        back = min(bars, len(hist) - 1)
        return hist[-1] / hist[-1 - back] - 1.0

    def _order(self, side, sym, amount_key, amount):
        self.order_no += 1
        return {"side": side, "client_id": "o%d" % self.order_no,
                "symbol": sym, amount_key: str(int(amount)),
                "max_slippage_bps": SLIPPAGE_BPS}

    def on_batch(self, batch):
        self.seq = batch["seq"]
        for bar in batch["bars"]:
            self.closes[bar["symbol"]].append(float(bar["c"]))
        account = batch["account"]
        cash = int(account["cash_quote_units"])
        equity = int(account["equity_quote_units"])
        held = {}
        for pos in account["positions"]:
            sym, qty = pos["symbol"], int(pos["qty"])
            held[sym] = qty
            if sym not in self.entry_px and qty > 0:
                # cost includes fees; per-unit entry in bar price units
                qs, ps = self.scale[sym]
                cost = int(pos["cost_quote_units"])
                self.entry_px[sym] = (cost * 10 ** (qs + ps)
                                      / (qty * 10 ** self.quote_scale))
                self.since[sym] = self.seq
        for sym in list(self.entry_px):
            if sym not in held:
                del self.entry_px[sym]
                self.since.pop(sym, None)
                self.cool_until[sym] = self.seq + COOLDOWN
        if self.seq < self.warmup or equity <= 0:
            return []
        bar_no = self.seq - self.warmup
        orders = []
        selling = set()
        for sym, qty in held.items():
            hist = self.closes[sym]
            if not hist or sym not in self.entry_px:
                continue
            r = hist[-1] / self.entry_px[sym] - 1.0
            if (r >= TAKE_PROFIT or r <= STOP_LOSS
                    or bar_no - self.since.get(sym, bar_no) >= MAX_HOLD):
                orders.append(self._order("sell", sym, "qty", qty))
                selling.add(sym)
        budget = int(cash * 0.995)
        if bar_no == 0:
            for sym in MAJORS:
                if sym in self.symbols and self.closes[sym]:
                    amt = int(PROBE_TOTAL * equity / len(MAJORS))
                    if amt > 10 ** self.quote_scale and amt <= budget:
                        orders.append(self._order(
                            "buy", sym, "notional_quote_units", amt))
                        budget -= amt
            return orders
        if bar_no > LAST_BUY_BAR:
            return orders
        cands = []
        for sym in self.symbols:
            if sym in held or sym in selling:
                continue
            if bar_no < self.cool_until.get(sym, -1):
                continue
            if len(self.closes[sym]) < 4:
                continue
            drop = self._ret(sym, 24)
            last = self._ret(sym, 1)
            if drop <= DIP_DROP and last > STAB_LAST:
                cands.append((drop, sym))
        cands.sort()
        slots = MAX_POSITIONS - len([s for s in held if s not in selling])
        # Late entries get less time to bounce before the forced
        # flatten, so taper their size instead of cutting them off.
        slice_frac = SLICE * (0.6 if bar_no > 54 else 1.0)
        for _drop, sym in cands[:max(0, slots)]:
            amt = min(int(slice_frac * equity), budget)
            if amt > 10 ** self.quote_scale:
                orders.append(self._order(
                    "buy", sym, "notional_quote_units", amt))
                budget -= amt
        return orders


def main():
    bot = None
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot = Bot(msg)
        elif kind == "batch":
            orders = bot.on_batch(msg)
            out.write(json.dumps({"type": "reply", "seq": msg["seq"],
                                  "orders": orders},
                                 separators=(",", ":")) + "\n")
            out.flush()
        elif kind == "done":
            return


if __name__ == "__main__":
    main()
