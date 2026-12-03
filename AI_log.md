# AI-use log

**Student:** Kvitoslava Yarish
**Assignment:** Sociology (T. Brik), HW5 — "Religion in Europe, 2036"
**Repository:** this one

---

## 1. Tool, tier, date

Claude (Claude Opus 5), web/app interface, `[your plan tier]`.
Single working session, **3 December 2026**, approx. 15:55–17:00 Kyiv time.

The AI had direct access to my working folder and to the downloaded WVS trend
file, so it ran the analysis on my machine rather than producing code for me to
run blind.

---

## 2. Exact prompts, verbatim, in order

Written as I typed them, mistakes included. Screenshots are noted in brackets.

1. `підсумуй` *(pasted the assignment email)*
2. `дай посилання на які сайти треба зареєструватися щоб взяьи дані`
3. `так які мені треба фалйи і де взяти зочу напйовніші дані`
4. *[screenshot of GESIS search results]* `which`
5. *[screenshot of the GESIS download dialog]*
6. *[screenshot of the WVS Data Download menu]*
7. *[pasted the EVS/WVS IVS documentation page text]*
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

**A second claim I have not yet verified.** The 2001 "no denomination" artefact
is inferred from the response distribution, not from documentation. It could be
checked directly against the WVS 2001 Serbia questionnaire to confirm whether
the no-denomination option was offered and how it was coded.

---

*Fields in `[square brackets]` are for me to complete.*
