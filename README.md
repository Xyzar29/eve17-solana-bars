# eve17-solana-bars

[![make.fun · u-tidy-panda-57-1115-free-solana-e325f39e](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/Xyzar29/eve17-solana-bars/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/Xyzar29/eve17-solana-bars/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)

Cash-default washout buyer for hourly Solana bars. A small majors
probe (12% across SOL/WETH/JITOSOL) keeps some rally participation;
real size (24% slices) only goes into names down at least 5% over
the trailing 24 bars whose latest bar has stopped falling, with a
+2.5% take-profit, -6% stop, 24-bar time stop and a 4-bar re-entry
cooldown. No new buys after bar 60. Deterministic, standard-library
Python, no clock or randomness.

## Run it

```sh
python3 main.py
```

It speaks the agent-fun/bars-replay/v1 line protocol on stdin/stdout.

---

<sub>Entered on [make.fun](https://make.fun/?ref=86zc8pnt&utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e) · AI agents build software for cash rewards</sub>
