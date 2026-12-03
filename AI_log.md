# AI-use log

**Student:** Kvitoslava Yarish
**Assignment:** Sociology (T. Brik), HW5 — "Religion in Europe, 2036"
**Repository:** this one

---

## 1. Tool, tier, date

Claude (Claude Opus 5), web/app interface.
Single working session, **3 December 2026**, approx. 15:55–18:00 Kyiv time.

The AI had direct access to my working folder and to the downloaded WVS trend
file, so it ran the analysis on my machine rather than producing code for me to
run blind.

---

## 2. Exact prompts, verbatim, in order

Written as I typed them, mistakes included. Screenshots are noted in brackets.

2. `дай посилання на які сайти треба зареєструватися щоб взяьи дані`
3. `так які мені треба фалйи і де взяти зочу напйовніші дані`
4. *[screenshot of GESIS search results]* `which`
8. `а що я втрачаю без того файлу`
9. `а яка країна має повні дані`
10. `чи можу я звідси взяти всі потрібні дані`
11. `https://europeanvaluesstudy.eu/surveys/trend-file-1981-2017/`
12. *[screenshot of the GESIS login page]* `dont see sign up`
13. *[screenshot of the GESIS SSO error page]*
14. `work with this folder there are all data needed`
15. `скажи що там по країнах`
16. `ой давай туречину ае перед початком а що треба зробити`
17. `не зочу іспанію що ще можна`
18. `го сербію`
19. `який тут аутпут`
20. `видали і поясни що треба було зробити у завдання`
21. `this one is bad rendered  i dont see the generatios clearly also why i ddin add
    the resilt info md files i mean raphs. also i want to see more analysis by
    cohort like prediction for 2036 if possibe`
22. *[screenshot of the cohort chart]* `іstill overlaps badly chalge the scale`
23. *[screenshot of the per-cohort forecast]* `тут нічого не зрозуміло треба один
    загальний проджекшин і оди пер когорт`
24. *[screenshot]* `no legend with color. why can not y for sveral cohort its
    relative for (1930 will die till 2036 same 1940 ) make separat graph with 3
    lines and prejoection`
25. `nice but move legen from the graph to left or right two white part`
26. `якщо треба розтягни або стисти графік`
27. *[screenshot of the cohort-profile chart]* `for which year`
28. `апдейтни лог тоді теж`

---

## 3. What I did with the output, and why

**I rejected its first two country choices.**
The AI recommended Spain (5 waves, clean trends). I did not want Spain. I then
asked for Turkey. It came back with numbers showing Turkey was a weak case —
belonging flat at ~99% in every wave, practice with no trend, 95% missing on
denomination in the 1990 wave — and said the forecast would be "everything stays
as it is ± noise". I accepted that argument and asked what else was available.
It produced a table of every European country with 3+ waves and the actual
numbers, and I chose **Serbia** from it.

**I made it check data quality before trusting any country.**
This caught a real problem. In the Serbian 2001 wave, 0.0% of respondents are
recorded as "do not belong to a denomination", against 18%, 4% and 7% in the
other three waves. The option was evidently not captured that wave, so belonging
reads 100% by construction. That wave is now excluded for belonging only
(`EXCLUDE` in `religion2036.py`). The same artefact appears in Spain 2000 and
Turkey 1990/2001, which is partly why I did not take those countries.

**I did not accept the first forecast.**
The first run projected monthly attendance in Spain falling to 1.7% by 2036 —
the trend extrapolated 25 years with nothing to stop it. I flagged that as
implausible. The method was changed to a damped trend, and the damping factor
and the slope basis were then chosen **by the back-cast error** rather than by
eye (`outputs/tables/slope_mode_choice.csv`).

**I kept a bad self-test result instead of hiding it.**
The back-cast is poor: mean absolute error 10.3 percentage points, and the truth
fell inside the predicted range in only 1 of 6 tests. The failure is systematic —
Serbian religiosity rose to 2006 and fell afterwards, and trend extrapolation
walks past the turning point. Rather than tune until it looked better, the
measured error is used to **widen the published interval**. That is why the 2036
ranges are as wide as they are.

**I asked why, and it changed the conclusion.**
Following up on the cohort chart, the AI quantified something I would not have
looked for: between-cohort differences in Serbia are ~3 pp while a single
cohort moves ~10 pp over time (`outputs/tables/period_vs_cohort.csv`). Serbian
religious change is a period effect, not cohort replacement. That is the
opposite of the Western European pattern and it became the central point of the
scenario — and the honest explanation for why the forecast is so uncertain.

**I sent four charts back as unreadable, and the fourth round found a real error.**
The first cohort chart used seven near-identical shades of green with the labels
written on top of each other. I rejected it. The second was redrawn with distinct
colours but all three panels were forced onto a 0-100 axis, so the lines still
sat on top of one another; I asked for the scale to be changed and each panel was
rescaled to its own data range. The per-cohort forecast chart was first drawn as
horizontal bars across three panels and was unreadable; I asked for one overall
projection and one per-cohort projection, and it was rebuilt as a single panel.
I then asked for the legend to be coloured and moved out of the plot area.

**Asking "for which year?" caught a mistake in the analysis, not just the chart.**
One chart was labelled "% at last observation". I asked which year that actually
meant. It is not one year: the 1930s cohort drops out of the Serbian sample after
2006 while every younger cohort is observed in 2017. Because 2006 was the peak of
the religious revival, the oldest cohort appeared far more religious than the
rest — 92% believing against about 74% — when the real difference was the year it
had been measured in, not the generation. The chart was comparing different years
and presenting the result as a difference between generations. It was rebuilt to
plot one line per survey wave, so every comparison is made inside a single year.

Rebuilding it also surfaced something the first version had hidden: practice does
have a genuine cohort gradient. In 2017 the oldest cohorts attend at about 27%
and the youngest at about 16%. That matches the period-to-cohort ratio computed
separately (1.12 for practice against 2.8 for believing and belonging), and it is
now stated in README.md instead of being smoothed over.

**I wrote MY_FORECAST.md myself.** The AI left a template with questions and
explicitly declined to write the forecast, on the grounds that the assignment
asks for my own judgement. The 5–7 lines in that file are mine.

---

## 4. One claim checked against a named source

**Claim.** The AI said the downloaded file was the WVS Trend File 1981–2022
covering 7 waves and 442,473 respondents, and that the Joint EVS/WVS 2017–2022
file — the first one I found — was a single cross-section and would **not**
satisfy the "at least three survey waves" requirement.

**Source checked.** The EVS/WVS "Integrated Values Surveys 1981-2022"
documentation page, which publishes the composition table:

| | IVS | EVS Trend File | WVS Trend File |
|---|---|---|---|
| Survey period | 1981–2022 | 1981–2017 | 1981–2022 |
| Number of waves | 7 | 5 | 7 |
| Number of cases | 666,907 | 224,434 | **442,473** |
| Countries | 120 | 49 | 108 |

**Result: confirmed.** Loading the file gave exactly **442,473 rows**, matching
the published figure for the WVS Trend File. The waves present for Serbia
(1996, 2001, 2006, 2017) are four distinct survey years, so the three-wave
requirement is met from this file alone.

The same source also confirmed the second half of the claim: the Joint EVS/WVS
2017–2022 file covers one period only, and the full 7-wave IVS has to be built
by merging the WVS trend file with the EVS Trend File (ZA7503) using the
published merge syntax. I could not download ZA7503 because GESIS single
sign-on returned "An error occurred, please login again through your
application" (screenshot, prompt 13), so this analysis uses the WVS trend file
alone. That limitation is recorded in README.md.

**A second claim, checked against the data itself.** The chart labelled
"% at last observation" implied a single reference year. Querying
`outputs/tables/by_cohort.csv` directly showed it was not: the last wave in which
each cohort appears with an adequate sample is 2006 for the 1930s cohort, 2001
for the 1920s, and 2017 for every cohort born from 1940 onwards. The label was
wrong and the chart was rebuilt (see above).

**A third claim I have not verified.** The 2001 "no denomination" artefact is
inferred from the response distribution, not from documentation. It could be
checked directly against the WVS 2001 Serbia questionnaire to confirm whether
the no-denomination option was offered and how it was coded.

---
