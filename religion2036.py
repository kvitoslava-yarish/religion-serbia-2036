"""
Religion in Europe 2036 - Serbia (WVS/EVS Trend File 1981-2022)
Believing / Belonging / Practice by birth cohort and wave, forecast to 2036.

Run:  python3 religion2036.py
"""
import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DTA  = os.path.join(HERE, "data", "Trends_VS_1981_2022_Stata_v4_1.dta")
CACHE= os.path.join(HERE, "data", "slim_cache.pkl")
TAB  = os.path.join(HERE, "outputs", "tables")
FIG  = os.path.join(HERE, "outputs", "figures")
COUNTRY = "SRB"
TARGET  = 2036
PHI        = 0.93      # damped-trend factor,  chosen by the back-cast
SLOPE_MODE = 'recent'  # within-cohort slope basis, chosen by the back-cast
RNG = np.random.default_rng(20361203)

# --------------------------------------------------------------------------
# 1. LOAD
# --------------------------------------------------------------------------
COLS = ["COUNTRY_ALPHA", "S020", "S017", "X002", "F034", "F025", "F028"]

def load():
    if os.path.exists(CACHE):
        return pd.read_pickle(CACHE)
    d = pd.read_stata(DTA, columns=COLS, convert_categoricals=False)
    d.to_pickle(CACHE)
    return d

# --------------------------------------------------------------------------
# 2. DEFINE THE THREE DIMENSIONS
#    believing  F034 == 1   "a religious person"       (2,3 = not religious / atheist)
#    belonging  F025 >  0   belongs to a denomination  (0 = no denomination)
#    practice   F028 in 1,2,3  attends >= once a month (4..8 = less often / never)
#    Negative codes are missing in the EVS/WVS trend file.
# --------------------------------------------------------------------------
DIMS = {
    "believing": ("F034", lambda s: (s == 1).astype(float), lambda s: s > 0),
    "belonging": ("F025", lambda s: (s > 0).astype(float),  lambda s: s >= 0),
    "practice":  ("F028", lambda s: s.isin([1, 2, 3]).astype(float), lambda s: s > 0),
}

# Waves where a dimension is NOT usable (documented in README / SCENARIO).
# Serbia 2001: 0.0% of respondents recorded as "do not belong to a denomination",
# i.e. the no-denomination option was not captured that wave -> belonging is 100%
# by construction, not because every Serb belonged. Dropped for that dimension
# only; believing and practice from 2001 are kept.
EXCLUDE = {("belonging", 2001)}

def wmean(x, w):
    x = np.asarray(x, float); w = np.asarray(w, float)
    return np.nan if w.sum() <= 0 else float(np.average(x, weights=w))

def prep(d):
    s = d[(d.COUNTRY_ALPHA == COUNTRY) & (d.S017 > 0) & (d.X002 > 0)].copy()
    s["cohort"] = (s.X002 // 10 * 10).astype(int)          # 10-year birth cohorts
    s["age"] = s.S020 - s.X002
    s = s[(s.age >= 18) & (s.age <= 90)]
    return s

# --------------------------------------------------------------------------
# 3. SERIES BY WAVE AND BY COHORT
# --------------------------------------------------------------------------
def by_wave(s):
    rows = []
    for y, g in s.groupby("S020"):
        r = {"year": int(y), "n": len(g)}
        for dim, (var, pos, valid) in DIMS.items():
            if (dim, int(y)) in EXCLUDE:
                r[dim] = np.nan; r[dim + "_n"] = 0
                continue
            v = g[valid(g[var])]
            r[dim] = 100 * wmean(pos(v[var]), v.S017)
            r[dim + "_n"] = len(v)
        rows.append(r)
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)

def by_cohort(s, min_n=40):
    rows = []
    for (y, c), g in s.groupby(["S020", "cohort"]):
        r = {"year": int(y), "cohort": int(c), "n": len(g), "age": int(y - c - 5)}
        for dim, (var, pos, valid) in DIMS.items():
            if (dim, int(y)) in EXCLUDE:
                r[dim] = np.nan; continue
            v = g[valid(g[var])]
            r[dim] = 100 * wmean(pos(v[var]), v.S017) if len(v) >= min_n else np.nan
        rows.append(r)
    return pd.DataFrame(rows).sort_values(["cohort", "year"]).reset_index(drop=True)

# --------------------------------------------------------------------------
# 4. FORECAST  -  cohort-component projection
#
#    Each birth cohort carries its own level. Two things move the national
#    figure between now and 2036:
#      (a) COHORT REPLACEMENT - old cohorts die out, new ones enter adulthood
#      (b) WITHIN-COHORT DRIFT - a cohort's own level changes as it ages
#
#    Scenario LOW  : replacement only, each cohort frozen at its last value
#    Scenario HIGH : replacement + each cohort keeps its own observed drift
#    The published range is the span of the two, widened by sampling error.
# --------------------------------------------------------------------------
def cohort_trends(ct, dim, slope_mode="recent"):
    """Per-cohort last level and within-cohort slope (pp per year).

    slope_mode = "all"    -> least-squares slope over every wave the cohort appears in
                 "recent" -> slope of the LAST observed interval only

    Serbia's series reverses (revival to 2006, decline after), so a slope fitted
    over the whole history points the wrong way at the end. The back-cast in
    outputs/tables/slope_mode_choice.csv decides between the two.
    """
    out = {}
    for c, g in ct.dropna(subset=[dim]).groupby("cohort"):
        g = g.sort_values("year")
        if len(g) == 1:
            sl = np.nan
        elif slope_mode == "recent":
            sl = (g[dim].iloc[-1] - g[dim].iloc[-2]) / (g.year.iloc[-1] - g.year.iloc[-2])
        else:
            sl = np.polyfit(g.year, g[dim], 1)[0]
        out[c] = dict(level=g[dim].iloc[-1], year=int(g.year.iloc[-1]), slope=sl, k=len(g))
    return out

def damped_horizon(years, phi=PHI):
    """Damped trend (Gardner & McKenzie): a slope that fades instead of running
    forever. Returns the effective number of years the slope is applied for.
    phi=1 -> undamped (slope x years); phi<1 -> converges to slope x 1/(1-phi)."""
    if phi >= 1:
        return float(years)
    return float((1 - phi ** years) / (1 - phi))


def cohort_gradient(tr, dim):
    """Between-cohort gradient: how each successive birth cohort differs."""
    cs = sorted(tr); lv = [tr[c]["level"] for c in cs]
    if len(cs) < 3:
        return 0.0, np.mean(lv) if lv else 0.0
    b, a = np.polyfit(cs, lv, 1)
    return b, a

def project(ct, dim, target=TARGET, scenario="high", phi=PHI, slope_mode=SLOPE_MODE):
    tr = cohort_trends(ct, dim, slope_mode)
    if not tr:
        return np.nan
    grad, icpt = cohort_gradient(tr, dim)
    slopes = [v["slope"] for v in tr.values() if np.isfinite(v["slope"])]
    typical_slope = float(np.median(slopes)) if slopes else 0.0

    # cohorts alive and adult (18-85) in the target year
    cohorts = [c for c in range(1940, target - 17, 10) if 18 <= target - c - 5 <= 85]
    levels, weights = [], []
    for c in cohorts:
        if c in tr:
            lv = tr[c]["level"]
            if scenario == "high":
                sl = tr[c]["slope"] if np.isfinite(tr[c]["slope"]) else typical_slope
                lv = lv + sl * damped_horizon(target - tr[c]["year"], phi)
        else:
            # cohort never observed -> read off the between-cohort gradient
            lv = icpt + grad * c
        levels.append(min(100.0, max(0.0, lv)))
        # demographic weight: flat for working-age cohorts, tapered for the oldest
        age = target - c - 5
        weights.append(1.0 if age <= 65 else max(0.15, 1 - (age - 65) / 30))
    return float(np.average(levels, weights=weights))

def bootstrap_band(s, dim, target=TARGET, B=200, phi=PHI, slope_mode=SLOPE_MODE):
    """Sampling error around the projection, by resampling respondents."""
    lo, hi = [], []
    for _ in range(B):
        bs = s.sample(len(s), replace=True, random_state=int(RNG.integers(1e9)))
        ct = by_cohort(bs)
        if ct[dim].notna().sum() < 6:
            continue
        lo.append(project(ct, dim, target, "low", phi, slope_mode))
        hi.append(project(ct, dim, target, "high", phi, slope_mode))
    lo = [x for x in lo if np.isfinite(x)]; hi = [x for x in hi if np.isfinite(x)]
    if not lo or not hi:
        return np.nan, np.nan
    return float(np.percentile(lo, 5)), float(np.percentile(hi, 95))

# --------------------------------------------------------------------------
# 5. BACK-CAST SELF-TEST
#    Hide the last wave, fit on everything before it, predict it, compare.
# --------------------------------------------------------------------------
def backcast(s, phi=PHI, slope_mode=SLOPE_MODE):
    waves = sorted(s.S020.unique())
    rows = []
    for held in waves[2:]:                      # need >=2 waves to fit
        train = s[s.S020 < held]
        ct = by_cohort(train)
        actual = by_wave(s[s.S020 == held]).iloc[0]
        for dim in DIMS:
            if (dim, int(held)) in EXCLUDE or ct[dim].notna().sum() < 6:
                continue
            pl = project(ct, dim, held, "low", phi, slope_mode)
            ph = project(ct, dim, held, "high", phi, slope_mode)
            mid = np.nanmean([pl, ph])
            act = actual[dim]
            if not np.isfinite(act):
                continue
            rows.append(dict(held_out_wave=int(held), dimension=dim,
                             actual=round(act, 1), pred_low=round(pl, 1),
                             pred_high=round(ph, 1), pred_mid=round(mid, 1),
                             error_pp=round(mid - act, 1),
                             in_range=bool(min(pl, ph) - .5 <= act <= max(pl, ph) + .5),
                             n_train_waves=int(train.S020.nunique()), phi=phi,
                             slope_mode=slope_mode))
    return pd.DataFrame(rows)

def period_vs_cohort(ct):
    """Is the change driven by generations replacing each other, or by everyone
    moving at once? Compare the spread BETWEEN cohorts inside a wave with the
    spread of a cohort ACROSS waves. Cohort-driven change -> big between-cohort
    spread. Period-driven change -> small between-cohort spread, big over-time
    spread."""
    rows = []
    for dim in DIMS:
        g = ct.dropna(subset=[dim])
        g = g[g.n >= 40]
        between = g.groupby("year")[dim].std().mean()      # cohorts differ inside a wave
        within  = g.groupby("cohort")[dim].std().mean()    # one cohort moves over time
        rows.append(dict(dimension=dim,
                         sd_between_cohorts_pp=round(float(between), 1),
                         sd_within_cohort_over_time_pp=round(float(within), 1),
                         ratio_period_to_cohort=round(float(within / between), 2)
                         if between and between == between else np.nan))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 6. CHARTS
# --------------------------------------------------------------------------
def charts(wv, ct, fc):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.dpi": 200,
                         "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5})
    COL = {"believing": "#1d6a96", "belonging": "#b5561f", "practice": "#2e7d5b"}
    INK, MUT = "#1f2933", "#8a9099"

    # Fig 1 - three dimensions over time + forecast range
    f, ax = plt.subplots(figsize=(7.0, 3.6))
    for dim, c in COL.items():
        g = wv.dropna(subset=[dim])
        ax.plot(g.year, g[dim], "-o", color=c, lw=2, ms=5, label=dim.capitalize())
        lo, hi = fc[dim]["low"], fc[dim]["high"]
        ax.plot([g.year.iloc[-1], TARGET], [g[dim].iloc[-1], (lo + hi) / 2],
                ":", color=c, lw=1.4)
        ax.fill_between([TARGET - .7, TARGET + .7], lo, hi, color=c, alpha=.30)
        ax.annotate(f"{lo:.0f}-{hi:.0f}%", (TARGET, (lo + hi) / 2), xytext=(8, 0),
                    textcoords="offset points", color=c, fontsize=8, va="center")
    ax.axvline(wv.year.max(), color=MUT, ls="--", lw=.8)
    ax.text(wv.year.max() + .6, 96, "last observed wave", fontsize=7.5, color=MUT)
    ax.set_xlim(1988, 2043); ax.set_ylim(0, 100)
    ax.set_ylabel("% of adults"); ax.set_xlabel("")
    ax.set_title(f"Religion in Serbia, 1996-2017 and projected to {TARGET}",
                 loc="left", fontweight="bold", color=INK)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    f.tight_layout(); f.savefig(f"{FIG}/fig1_three_dimensions.png"); plt.close(f)

    # Fig 2 - cohort panels
    f, axes = plt.subplots(1, 3, figsize=(9.6, 3.1), sharey=True)
    for ax, (dim, c) in zip(axes, COL.items()):
        for co, g in ct.dropna(subset=[dim]).groupby("cohort"):
            if len(g) < 2:
                continue
            ax.plot(g.year, g[dim], "-o", ms=3, lw=1.3, alpha=.85,
                    color=plt.cm.viridis((co - 1900) / 110))
            ax.annotate(str(co)[-2:] + "s", (g.year.iloc[-1], g[dim].iloc[-1]),
                        xytext=(3, 0), textcoords="offset points", fontsize=6.5,
                        color=MUT, va="center")
        ax.set_title(dim.capitalize(), loc="left", fontsize=9.5,
                     fontweight="bold", color=c)
        ax.set_ylim(0, 100)
    axes[0].set_ylabel("% of adults in cohort")
    f.suptitle("Each line is one birth cohort followed across waves",
               x=.01, ha="left", fontsize=10, fontweight="bold", color=INK)
    f.tight_layout(rect=[0, 0, 1, .94])
    f.savefig(f"{FIG}/fig2_cohorts.png"); plt.close(f)

    # Fig 3 - cohort levels at last observation
    f, ax = plt.subplots(figsize=(6.4, 3.2))
    for dim, c in COL.items():
        tr = cohort_trends(ct, dim, SLOPE_MODE)
        cs = sorted(tr); vals = [tr[k]["level"] for k in cs]
        ax.plot(cs, vals, "-o", color=c, lw=1.8, ms=5, label=dim.capitalize())
    ax.set_xlabel("Birth cohort"); ax.set_ylabel("% at last observation")
    ax.set_ylim(0, 100)
    ax.set_title("Younger cohorts start lower on every dimension",
                 loc="left", fontweight="bold", color=INK)
    ax.legend(frameon=False, fontsize=8)
    f.tight_layout(); f.savefig(f"{FIG}/fig3_cohort_gradient.png"); plt.close(f)

    # Fig 4 - back-cast
    bc = pd.read_csv(f"{TAB}/backcast.csv")
    if len(bc):
        f, ax = plt.subplots(figsize=(6.4, 3.0))
        x = np.arange(len(bc))
        ax.errorbar(x, bc.pred_mid,
                    yerr=[bc.pred_mid - bc[["pred_low","pred_high"]].min(axis=1),
                          bc[["pred_low","pred_high"]].max(axis=1) - bc.pred_mid],
                    fmt="o", color=MUT, capsize=4, label="predicted (range)")
        ax.scatter(x, bc.actual, color="#b5561f", zorder=5, label="actual")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{r.dimension}\n{r.held_out_wave}" for r in bc.itertuples()],
                           fontsize=7.5)
        ax.set_ylabel("% of adults"); ax.set_ylim(0, 100)
        ax.set_title("Self-test: hide a wave, predict it, compare",
                     loc="left", fontweight="bold", color=INK)
        ax.legend(frameon=False, fontsize=8)
        f.tight_layout(); f.savefig(f"{FIG}/fig4_backcast.png"); plt.close(f)

# --------------------------------------------------------------------------
# 7. MAIN
# --------------------------------------------------------------------------
def main():
    os.makedirs(TAB, exist_ok=True); os.makedirs(FIG, exist_ok=True)
    d = load(); s = prep(d)
    print(f"{COUNTRY}: {len(s):,} respondents, waves {sorted(s.S020.unique())}")

    wv = by_wave(s);  wv.to_csv(f"{TAB}/by_wave.csv", index=False)
    ct = by_cohort(s); ct.to_csv(f"{TAB}/by_cohort.csv", index=False)
    print("\n--- BY WAVE (%) ---")
    print(wv[["year", "n", "believing", "belonging", "practice"]].round(1).to_string(index=False))

    tune = []
    for sm in ["all", "recent"]:
        for phi in [1.0, 0.93, 0.85]:
            t = backcast(s, phi, sm)
            if len(t):
                tune.append(dict(slope_mode=sm, phi=phi,
                                 MAE_pp=round(t.error_pp.abs().mean(), 2),
                                 max_err=round(t.error_pp.abs().max(), 2),
                                 hit_rate=round(t.in_range.mean(), 2), n_tests=len(t)))
    tu = pd.DataFrame(tune).sort_values("MAE_pp")
    tu.to_csv(f"{TAB}/slope_mode_choice.csv", index=False)
    print("\n--- CHOOSING THE METHOD BY BACK-CAST ERROR ---")
    print(tu.to_string(index=False))

    pc = period_vs_cohort(ct); pc.to_csv(f"{TAB}/period_vs_cohort.csv", index=False)
    print("\n--- PERIOD EFFECT OR COHORT REPLACEMENT? ---")
    print(pc.to_string(index=False))

    bc = backcast(s, PHI); bc.to_csv(f"{TAB}/backcast.csv", index=False)
    print(f"\n--- BACK-CAST SELF-TEST (phi={PHI}) ---")
    print(bc.to_string(index=False) if len(bc) else "not enough waves")
    if len(bc):
        print(f"  mean absolute error {bc.error_pp.abs().mean():.1f} pp"
              f" | truth inside range {int(bc.in_range.sum())}/{len(bc)}")

    # The back-cast says how wrong this method is on this series. Use that error
    # to set the WIDTH of the published interval, instead of trusting the two
    # scenarios to bracket the truth on their own (they did so only 1 time in 6).
    cal = {}
    if len(bc):
        for dim in DIMS:
            e = bc[bc.dimension == dim].error_pp.abs()
            cal[dim] = float(e.mean()) if len(e) else float(bc.error_pp.abs().mean())
    MAE_ALL = float(bc.error_pp.abs().mean()) if len(bc) else 8.0

    fc = {}
    print("\n--- FORECAST 2036 ---")
    for dim in DIMS:
        lo_s = project(ct, dim, TARGET, "low")
        hi_s = project(ct, dim, TARGET, "high")
        b_lo, b_hi = bootstrap_band(s, dim, TARGET)
        core_lo = float(np.nanmin([lo_s, hi_s, b_lo]))
        core_hi = float(np.nanmax([lo_s, hi_s, b_hi]))
        err = cal.get(dim, MAE_ALL)
        lo = max(0.0, core_lo - err)
        hi = min(100.0, core_hi + err)
        last = wv.dropna(subset=[dim]).iloc[-1]
        fc[dim] = dict(low=round(lo, 1), high=round(hi, 1),
                       mid=round((lo + hi) / 2, 1),
                       core_low=round(core_lo, 1), core_high=round(core_hi, 1),
                       backcast_MAE_pp=round(err, 1),
                       last_obs=round(float(last[dim]), 1),
                       last_year=int(last.year),
                       scen_replacement_only=round(lo_s, 1),
                       scen_trend_continues=round(hi_s, 1))
        print(f"  {dim:10} {last[dim]:5.1f}% ({int(last.year)})  ->  "
              f"{lo:4.1f}-{hi:4.1f}%   core {core_lo:.1f}-{core_hi:.1f}"
              f" widened by back-cast error +/-{err:.1f}pp")

    json.dump(fc, open(f"{TAB}/forecast_2036.json", "w"), indent=2)
    pd.DataFrame(fc).T.to_csv(f"{TAB}/forecast_2036.csv")
    charts(wv, ct, fc)
    print(f"\nwritten: {TAB} and {FIG}")

if __name__ == "__main__":
    main()
