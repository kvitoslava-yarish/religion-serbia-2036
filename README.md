# Religion in Serbia, 2036

Homework 5, Sociology (T. Brik), KSE — Kvitoslava Yarish

**Question.** What will religion in Serbia look like in 2036 — who will believe,
who will belong, who will practise?

## Data

WVS/EVS Trend File 1981–2022 (v4.1), World Values Survey Association.
Serbia, 4 waves: **1996, 2001, 2006, 2017**; 4,736 respondents aged 18–90
after cleaning. All figures use the survey weight `S017`.

| Dimension | Variable | Coded as |
|---|---|---|
| Believing | `F034` | "a religious person" (vs not religious / convinced atheist) |
| Belonging | `F025` | belongs to any denomination (vs "do not belong to a denomination") |
| Practice | `F028` | attends religious services at least once a month |

**One wave is dropped for one dimension.** In 2001, 0.0% of Serbian respondents
were recorded as "do not belong to a denomination" — in every other wave that
share is 18%, 4% and 7%. The option was not captured that wave, so belonging
reads 100% by construction. Belonging therefore rests on 3 waves; believing and
practice use all 4. This is recorded in `EXCLUDE` in the code.

## Method

A cohort-component projection, in `religion2036.py`:

1. Each dimension is computed by survey wave **and** by 10-year birth cohort.
2. Each cohort gets a level (its last observation) and a within-cohort slope.
3. For 2036 the adult cohorts are projected forward under two scenarios —
   **replacement only** (levels frozen, only the cohort mix changes) and
   **trend continues** (each cohort keeps drifting, with the trend damped so it
   fades rather than running for 19 years unchecked).
4. A bootstrap over respondents adds sampling error.
5. **The published interval is then widened by the back-cast error** (below).

Two method choices — the damping factor and whether the slope is fitted over all
waves or only the most recent interval — were decided by the self-test, not by
eye. The comparison is in `outputs/tables/slope_mode_choice.csv`.

## Self-test (back-cast)

Hide a wave, fit on everything before it, predict it, compare:

| Held-out wave | Dimension | Actual | Predicted (mid) | Error |
|---|---|---|---|---|
| 2006 | believing | 85.5 | 82.1 | −3.3 |
| 2006 | belonging | 96.3 | 78.9 | −17.4 |
| 2006 | practice | 27.4 | 21.0 | −6.4 |
| 2017 | believing | 74.3 | 90.9 | **+16.6** |
| 2017 | belonging | 92.9 | 98.0 | +5.1 |
| 2017 | practice | 20.1 | 33.0 | **+12.9** |

**Mean absolute error 10.3 pp. The truth fell inside the predicted range in only
1 case out of 6.**

The method fails in a specific, informative way: Serbian religiosity *rose* to
2006 and *fell* afterwards, and any trend-extrapolation walks straight past the
turning point. Predicting 2017 from 1996–2006 continues the rise and overshoots
by 17 pp.

Rather than hide this, the forecast interval is widened by the measured error.
That is what the self-test is for.

## Result

| Dimension | 2017 (observed) | 2036 (projected) |
|---|---|---|
| Believing | 74.3% | **56 – 84%** |
| Belonging | 92.9% | **81 – 100%** |
| Practice | 20.1% | **2 – 26%** |

## Why the intervals are so wide

`outputs/tables/period_vs_cohort.csv`:

| Dimension | SD between cohorts | SD of one cohort over time | ratio |
|---|---|---|---|
| believing | 3.7 pp | 10.2 pp | 2.76 |
| belonging | 2.7 pp | 7.6 pp | 2.78 |
| practice | 5.1 pp | 5.7 pp | 1.12 |

In Serbia the generations barely differ from each other, but every generation
moves together over time. Change is a **period effect**, not cohort replacement.
That is the opposite of the Western European pattern, where each new cohort
starts less religious and secularisation runs on demographic autopilot.

It also means forecasting is genuinely hard here. Cohort replacement — the one
component that *is* predictable — has almost nothing to work with. What moves
Serbian religiosity is whatever moved it in 1996–2006 and reversed after, and
that is not in the data.

## Files

```
religion2036.py              the whole system
SCENARIO.md                  one page for a general reader
MY_FORECAST.md               my own forecast, written last
AI_log.md                    AI-use log
outputs/tables/
  by_wave.csv                three dimensions by survey wave
  by_cohort.csv              three dimensions by cohort x wave
  backcast.csv               self-test results
  slope_mode_choice.csv      method chosen by back-cast error
  period_vs_cohort.csv       period effect vs cohort replacement
  forecast_2036.csv/.json    the projection
outputs/figures/
  fig1_three_dimensions.png  series + projected ranges
  fig2_cohorts.png           every cohort, every wave
  fig3_cohort_gradient.png   cohort levels at last observation
  fig4_backcast.png          predicted vs actual in the self-test
```

## Reproducing

Put `Trends_VS_1981_2022_Stata_v4_1.dta` in `data/` and run:

```bash
python3 religion2036.py
```

The data file is not in this repository (500 MB). Download it free, without
registration, from worldvaluessurvey.org → Data Download → WVS/EVS Trend
1981-2022.

## Limitations

- Four waves, the last in 2017. The projection runs 19 years past the last
  observation, and the self-test shows this method misses turning points.
- "Attends at least monthly" is one cut of a 7-point scale; a different cut
  moves the level but not the shape.
- The 2001 belonging gap leaves 3 points for that dimension.
- Repeated cross-sections, not a panel: cohorts are followed as groups, not as
  the same individuals.
- Serbia's borders and sampling frame changed over the period (FR Yugoslavia →
  Serbia and Montenegro → Serbia); Kosovo is not covered consistently.
- Association, not cause. Nothing here identifies why religiosity moved.

## Citation

Haerpfer, C., Inglehart, R., Moreno, A., Welzel, C., Kizilova, K.,
Diez-Medrano, J., Lagos, M., Norris, P., Ponarin, E. & Puranen, B. (eds.) 2022.
*World Values Survey Trend File (1981-2022) Cross-National Data-Set*. Madrid &
Vienna: JD Systems Institute & WVSA Secretariat. Version 4.1.0,
doi:10.14281/18241.27
