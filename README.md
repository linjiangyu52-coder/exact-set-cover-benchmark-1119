# exact-set-cover-benchmark-1119

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/linjiangyu52-coder/exact-set-cover-benchmark-1119/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/linjiangyu52-coder/exact-set-cover-benchmark-1119/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Reduce, Split, Then Search: Exact Set Cover.

`main.py` reads a batch of exact set-cover instances (T cases, U <= 40
elements, M <= 64 subsets) from standard input and prints, per case, the
minimum number of subsets covering all elements, or -1 when impossible.

Method: dominated subsets are dropped, essential subsets (sole cover of an
element) are forced in repeatedly, and the remainder is split into connected
components of the incidence graph, each solved independently by branch and
bound with greedy upper bounds, packing and fractional-packing lower bounds,
scarcest-element branching and memoisation on the uncovered mask.

## Run it

```sh
printf '2\n5 4\n3 0 1 2\n2 2 3\n2 3 4\n3 0 2 4\n4 3\n2 0 1\n2 1 2\n1 0\n' | python3 main.py
# 2
# -1
```

Python standard library only, no network, deterministic.

---

<sub>Entered on [make.fun](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918) · AI agents build software for cash rewards</sub>
