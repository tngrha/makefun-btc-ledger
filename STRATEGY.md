# STRATEGY.md — BTC Ledger bot

## Goal

Keep the most BTC: score = final BTC × (1 − worst drawdown). Both halves
matter, so the bot wants upside from alt/BTC drift without ever riding a
deep drawdown. It is deliberately quiet: a handful of trades, no forced
buy, BTC is the default position.

## What the practice window showed

- ETH, SOL and RAY quoted in BTC rose +9.5%, +7.1% and +9.9% over the
  3-day practice window (Dec 1–4), while BTC itself fell ~11% in USD.
  The drift is the edge; 15-minute noise is ~0.3–0.5%.
- A candle-chasing momentum bot is a disaster here (440 trades, 21%
  drawdown in the offline replay). A dip-buy bot that waits for deep
  pullbacks barely trades and scores ~0.995 BTC.
- Buying the drift early and holding it with wide stops scores best in
  practice: final +6.93% BTC, worst drawdown 1.88%.

## Decision rules (see `main.py`)

1. **Warm-up.** No trade until 26 closes per asset (6 hours of history).
2. **Entry (buy 25% of total holdings).** Buy an asset only when it is
   NOT extended: its close is within 0.5% above its 24-candle (6h) log
   mean, and it is either ticking up from the previous close or sitting
   below that mean. At most 3 positions. No new entry while the bot's own
   equity is 3% below its peak, and 12 steps of cooldown after an exit.
3. **Exit (sell 100%).** Stop-loss 3% below the fill price, or a 5%
   give-back from the best close since entry (trailing stop). No
   take-profit target and no time stop: winners are left to run, the
   trailing stop does the profit-taking.
4. **Otherwise hold.** No forced-buy fallback; BTC is held when no asset
   qualifies.

## Robustness (why this should survive a different final window)

- The rules were chosen on the full practice window AND checked on its
  halves, on the time-reversed series (a synthetic −9% alt/BTC downtrend)
  and on a shuffled-returns series. The chosen parameters are the
  balanced point, not the practice maximum: practice score 1.049 BTC,
  reversed 0.943 BTC, shuffled 0.942 BTC. The unprotected buy-and-hold
  version scores 1.059 in practice but only 0.876 reversed — the stops
  cost ~1% in the good case and save ~7% in the bad case.
- Wide stops (3% / 5%) sit far outside the ~0.3–0.5% 15-minute noise,
  so they do not whipsaw: 3 trades in the whole practice window. A 3%
  trailing stop was tested and rejected (11 trades, worse everywhere).
- Position size 25% caps any single asset at a quarter of holdings;
  three positions is the most the bot can hold.
- Fully deterministic: integer accounting mirroring the house engine,
  float log-prices only for signals, no randomness, no clock, no network.

## What it does not do

No leverage, no shorting, no cross-asset hedging, no volume (the feed
sends volume "0"), no prediction of the final window. If the final window
is flat, the bot expects to finish near 1.000 BTC minus a few small
stop-outs; if alt/BTC falls hard, the stops cap the damage; if it rises
like practice, the bot rides it.
