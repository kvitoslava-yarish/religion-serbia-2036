# Religion in Serbia, 2036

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

![Self-test](outputs/figures/fig4_backcast.png)

## Result

| Dimension | 2017 (observed) | 2036 (projected) |
|---|---|---|
| Believing | 74.3% | **56 – 84%** |
| Belonging | 92.9% | **81 – 100%** |
| Practice | 20.1% | **2 – 26%** |

![Three dimensions and the 2036 range](outputs/figures/fig1_three_dimensions.png)

## The same forecast, cohort by cohort

`outputs/tables/cohort_forecast_2036.csv` opens up the national number. Each
birth cohort is carried forward on its own. The dashed line with open circles is
where each cohort actually stood in **2017**; the solid line with the shaded band
is where it is projected to be in **2036**, the band being the span between the
two scenarios. The two right-most cohorts were too young to be surveyed in 2017,
so they have a projected point but no observation.

![Each cohort projected to 2036](outputs/figures/fig5_cohort_forecast.png)

| Cohort | Age in 2036 | Believing 2036 | Belonging 2036 | Practice 2036 |
|---|---|---|---|---|
| born 1950s | 81 | 67 – 75% | 83 – 90% | 15 – 21% |
| born 1960s | 71 | 62 – 73% | 95 – 96% | 14 – 19% |
| born 1970s | 61 | 64 – 74% | 89 – 94% | 8 – 21% |
| born 1980s | 51 | 62 – 74% | 94 – 96% | 11 – 17% |
| born 1990s | 41 | 65 – 76% | 90 – 93% | 11 – 16% |
| born 2000s* | 31 | 73% | 95% | 13% |
| born 2010s* | 21 | 72% | 95% | 11% |

\* Too young to have been surveyed in 2017; their level is read off the
between-cohort gradient, so it carries no range of its own.

Read it left to right: the lines are almost flat. The cohort that will be 81 in
2036 and the cohort that will be 21 land in nearly the same place — believing
around 71–72%, belonging around 86–95%, practice around 11–18%. Across sixty
years of birth cohorts, believing moves by one percentage point.

That flatness is the whole forecast. A country secularises through cohort
replacement only when the incoming cohorts are lower than the outgoing ones.
Serbia's are not, so replacing the entire adult population between now and 2036
barely moves the national figure. Whatever happens to religion in Serbia will
have to happen to everyone at once, the way 1996–2006 did.

## Why the intervals are so wide

`outputs/tables/period_vs_cohort.csv`:

| Dimension | SD between cohorts | SD of one cohort over time | ratio |
|---|---|---|---|
| believing | 3.7 pp | 10.2 pp | 2.76 |
| belonging | 2.7 pp | 7.6 pp | 2.78 |
| practice | 5.1 pp | 5.7 pp | 1.12 |

![Every cohort across waves](outputs/figures/fig2_cohorts.png)

*Each panel is scaled to its own data range so the individual cohort lines are
readable. In absolute terms the cohorts are only a few percentage points apart —
the vertical separation here is a zoom, not a large difference. What the chart
shows is the shape: every generation rises to 2006 and falls after, together.*

![Cohort profile by survey wave](outputs/figures/fig3_cohort_gradient.png)

*Each line is one survey wave, so every comparison is made within a single year.
Reading left to right inside any one line: the generations sit at almost the same
level. Reading between the lines: the whole curve lifts to 2006 and drops back by
2017. Practice is the partial exception — in 2017 the older cohorts still attend
somewhat more than the younger ones, which is why its period-to-cohort ratio
(1.12) is much lower than believing's or belonging's (2.8).*

An earlier version of this chart plotted each cohort "at its last observation".
That was misleading: the 1930s cohort drops out of the sample after 2006, the
peak year of the revival, so it appeared far more religious than the rest when
the real difference was the year it was measured in.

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
  by_wave.csv                  three dimensions by survey wave
  by_cohort.csv                three dimensions by cohort x wave
  cohort_forecast_2036.csv     every cohort projected to 2036
  backcast.csv                 self-test results
  slope_mode_choice.csv        method chosen by back-cast error
  period_vs_cohort.csv         period effect vs cohort replacement
  forecast_2036.csv/.json      the national projection
outputs/figures/
  fig1_three_dimensions.png    series + projected ranges
  fig2_cohorts.png             every cohort, every wave
  fig3_cohort_gradient.png     cohort profile within each survey wave
  fig4_backcast.png            predicted vs actual in the self-test
  fig5_cohort_forecast.png     every cohort projected to 2036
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
