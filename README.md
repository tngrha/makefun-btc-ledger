[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/tngrha/makefun-btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/tngrha/makefun-btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# BTC Ledger bot

A quiet mean-drift bot for the make.fun BTC Ledger competition: it starts
with 1 BTC of paper money and trades ETH, SOL and RAY against BTC on
15-minute candles. It buys an asset at 25% of total holdings when the
asset is not extended above its 6-hour mean and shows a small bounce,
then holds it behind a 3% stop-loss and a 5% trailing stop. No
take-profit, no forced buy — BTC is the default.

Practice window (Dec 1–4, 2026, kit `grade-local`): score
**1,049,170,717,723 pBTC**, final **1,069,252,604,083 pBTC**, worst drawdown
**18,781 ppm**, **3 trades**. See `STRATEGY.md` for the rules and the
robustness checks (split halves, time-reversed and shuffled series).

Run it: `python3 main.py` — stdlib only, reads JSON candle lines on
stdin, writes exactly one JSON decision per line, exits on EOF.
