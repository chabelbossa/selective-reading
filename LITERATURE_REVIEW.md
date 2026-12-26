# Methods and attribution

These are the closest precedents for interpreting this experiment. The project makes no priority claim or approximation guarantee for the greedy rules.

## Choosing an observation

- [Near Optimal Bayesian Active Learning for Decision Making](https://proceedings.mlr.press/v33/javdani14.html) studies overlapping decision regions. Here a region is the set of worlds in which a path is feasible and within tolerance. Several paths can qualify. Pair separation scores disagreement about a single candidate. Results proved for other greedy objectives do not transfer to this rule.
- [Bayesian Active Edge Evaluation on Expensive Graphs](https://www.ijcai.org/proceedings/2018/679) considers expensive graph observations. Here a query concerns a shared Boolean fact, which can affect several edges with opposite signs.
- [Leveraging Experience in Lazy Search](https://arxiv.org/abs/2110.04669) is a precedent for learning which checks to perform. This study uses the small-state dynamic program to supply expected-cost targets for a linear ranker and a neural ranker. [One- and two-step value](src/aletheia/acquisition.py) provide analytical controls using the same observations.

## Deciding whether to answer

The calibration rank follows the finite-sample construction in [A Gentle Introduction to Conformal Prediction](https://arxiv.org/abs/2107.07511). An adaptive planner can inspect several candidate answers before returning one. [PASC](https://arxiv.org/abs/2605.18812) and [Selection-Safe Conformal Early Exit](https://arxiv.org/abs/2610.20773) are related work on joint calibration and adaptive stopping. [Budgeted conformal evidence acquisition](https://arxiv.org/abs/2606.16667) also studies when another observation is worth buying.

The [mathematical note](MATHEMATICAL_FOUNDATIONS.md) defines this study's own score. Each calibration workflow contributes a maximum over eligible prefixes with a bad proposal. The deployed workflow can change its proposal as it reads. The event being bounded is returning an unacceptable decision on a new request under exchangeability. Conditional error among answered requests is reported separately.

## Implementation and assets

The synthetic workflows, English templates, fixtures, code, figures and analyses were created for this project. The compact models use a local implementation of [Adam](https://arxiv.org/abs/1412.6980). Public tests include direct enumeration and mutually conflicting prerequisites.

The optional diagnostic uses [Snowflake Arctic Embed XS](https://huggingface.co/Snowflake/snowflake-arctic-embed-xs), described in [the authors' technical report](https://arxiv.org/abs/2405.05374). The [adapter](src/aletheia/frozen.py) pins the revision and file digests. Its two text anchors, scoring temperature and padding are choices made for this experiment. No model weights or dependency binaries are included. The [lockfile](uv.lock) identifies the packages for local installation.
