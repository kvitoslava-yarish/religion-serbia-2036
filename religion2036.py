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

def cohort_forecast(ct, target=TARGET, phi=PHI, slope_mode=SLOPE_MODE):
    """Project EACH birth cohort separately to the target year.

    Shows which cohorts are carried forward from observation and which are new
    (born after the last survey, so their level is read off the between-cohort
    gradient). This is the detail behind the single national number."""
    rows = {}
    for dim in DIMS:
        tr = cohort_trends(ct, dim, slope_mode)
        if not tr:
            continue
        grad, icpt = cohort_gradient(tr, dim)
        slopes = [v["slope"] for v in tr.values() if np.isfinite(v["slope"])]
        typ = float(np.median(slopes)) if slopes else 0.0
        for c in range(1940, target - 17, 10):
            age = target - c - 5
            if not (18 <= age <= 85):
                continue
            r = rows.setdefault(c, dict(cohort=c, age_in_2036=age,
                                        status="observed" if c in tr else "new (extrapolated)"))
            if c in tr:
                lv, yr = tr[c]["level"], tr[c]["year"]
                sl = tr[c]["slope"] if np.isfinite(tr[c]["slope"]) else typ
                frozen = lv
                drift = lv + sl * damped_horizon(target - yr, phi)
                r[f"{dim}_last_obs"] = round(lv, 1)
                r[f"{dim}_last_year"] = yr
            else:
                frozen = drift = icpt + grad * c
                r[f"{dim}_last_obs"] = np.nan
                r[f"{dim}_last_year"] = np.nan
            r[f"{dim}_2036_low"] = round(min(100, max(0, min(frozen, drift))), 1)
            r[f"{dim}_2036_high"] = round(min(100, max(0, max(frozen, drift))), 1)
    out = pd.DataFrame(rows.values()).sort_values("cohort")
    cols = ["cohort", "age_in_2036", "status"]
    for dim in DIMS:
        cols += [f"{dim}_last_obs", f"{dim}_2036_low", f"{dim}_2036_high"]
    return out[[c for c in cols if c in out.columns]]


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
def charts(wv, ct, fc, cf=None):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.dpi": 200,
                         "axes.grid": True, "grid.alpha": .25, "grid.linewidth": .5})
    COL = {"believing": "#1d6a96", "belonging": "#b5561f", "practice": "#2e7d5b"}
    INK, MUT = "#1f2933", "#8a9099"
    # distinct, ordered palette for birth cohorts (oldest -> youngest)
    COH_COL = {1910: "#6b4e2e", 1920: "#8c5a2b", 1930: "#c2762a",
               1940: "#d4a12a", 1950: "#7fa63f", 1960: "#2e8b57",
               1970: "#2f8fa8", 1980: "#3b5fb0", 1990: "#6a4ca8",
               2000: "#8e4b9e", 2010: "#a8457a"}
    def ccol(c): return COH_COL.get(c, "#999999")

    # ---- Fig 1: three dimensions + forecast band -------------------------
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
    ax.set_ylabel("% of adults")
    ax.set_title(f"Religion in Serbia, 1996-2017 and projected to {TARGET}",
                 loc="left", fontweight="bold", color=INK)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    f.tight_layout(); f.savefig(f"{FIG}/fig1_three_dimensions.png"); plt.close(f)

    # ---- Fig 2: cohorts, one panel per dimension -------------------------
    # Each panel is scaled to its OWN data range. On a shared 0-100 axis the
    # cohort lines sit on top of each other and nothing is readable; zoomed in,
    # you can see both that the cohorts are only a few points apart AND that
    # they all move tens of points together over time.
    use = ct[(ct.n >= 60)].dropna(subset=list(DIMS), how="all")
    cohorts = sorted(c for c in use.cohort.unique()
                     if use[use.cohort == c].shape[0] >= 2 and 1930 <= c <= 1990)
    f, axes = plt.subplots(1, 3, figsize=(11.0, 4.6))
    for ax, (dim, dcol) in zip(axes, COL.items()):
        g0 = use.dropna(subset=[dim])
        for co in cohorts:
            g = g0[g0.cohort == co].sort_values("year")
            if len(g) < 2:
                continue
            ax.plot(g.year, g[dim], "-o", ms=5, lw=2.2, color=ccol(co),
                    alpha=.95, zorder=3, markeredgecolor="white", markeredgewidth=1.0)
        lo, hi = g0[dim].min(), g0[dim].max()
        pad = max(2.0, (hi - lo) * 0.12)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlim(1994, 2019)
        ax.set_xticks([1996, 2001, 2006, 2017])
        ax.tick_params(labelsize=8.5)
        ax.set_ylabel("% of adults in that cohort", fontsize=8.5)
        ax.set_title(f"{dim.capitalize()}   ({lo:.0f}-{hi:.0f}% range shown)",
                     loc="left", fontsize=10.5, fontweight="bold", color=dcol, pad=8)
    handles = [Line2D([], [], color=ccol(c), lw=2.6,
                      label=f"born {c}s  ({2017 - c - 5} yrs in 2017)")
               for c in cohorts]
    ncol = 4 if len(cohorts) > 4 else len(cohorts)
    f.legend(handles=handles, frameon=False, fontsize=8.5, ncol=ncol,
             loc="lower center", bbox_to_anchor=(.5, .012), columnspacing=2.2,
             handlelength=1.8, handletextpad=.6)
    f.suptitle("Every generation moves together - note each panel has its own scale",
               x=.012, ha="left", fontsize=11, fontweight="bold", color=INK)
    f.tight_layout(rect=[0, .15, 1, .93])
    f.savefig(f"{FIG}/fig2_cohorts.png"); plt.close(f)

    # ---- Fig 3: cohort profile, one line per survey wave -----------------
    # NOT "at last observation": different cohorts were last seen in different
    # waves (the 1930s cohort drops out after 2006, which was the peak of the
    # revival), so a last-observation chart compares different years and makes
    # the oldest cohort look unusually religious. Here each wave is drawn
    # separately, so every comparison is within one year.
    g0 = ct[ct.n >= 40]
    waves = sorted(g0.year.unique())
    wcol = {w: c for w, c in zip(waves, ["#cfd6dc", "#9fb0bd", "#5d7a8c", "#1f2933"])}
    f, axes = plt.subplots(1, 3, figsize=(11.6, 3.9))
    for ax, (dim, dcol) in zip(axes, COL.items()):
        gg = g0.dropna(subset=[dim])
        for w in waves:
            d = gg[(gg.year == w) & (gg.cohort.between(1930, 1990))].sort_values("cohort")
            if len(d) < 3:
                continue
            ax.plot(d.cohort, d[dim], "-o", ms=5, lw=2.2, color=wcol[w],
                    label=str(int(w)), zorder=3,
                    markeredgecolor="white", markeredgewidth=.9)
        lo, hi = gg[dim].min(), gg[dim].max()
        pad = max(2.0, (hi - lo) * .14)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xticks([1930, 1950, 1970, 1990])
        ax.tick_params(labelsize=8.5)
        ax.set_xlabel("Birth cohort", fontsize=8.5)
        ax.set_title(dim.capitalize(), loc="left", fontsize=10.5,
                     fontweight="bold", color=dcol, pad=6)
    axes[0].set_ylabel("% of adults in that cohort", fontsize=8.5)
    axes[0].legend(frameon=False, fontsize=8.5, title="Survey wave",
                   title_fontsize=8.5, loc="best")
    f.suptitle("Within one wave the cohort profile is nearly flat; "
               "between waves the whole curve shifts",
               x=.012, ha="left", fontsize=11, fontweight="bold", color=INK)
    f.tight_layout(rect=[0, 0, 1, .91])
    f.savefig(f"{FIG}/fig3_cohort_gradient.png"); plt.close(f)

    # ---- Fig 4: back-cast -------------------------------------------------
    bc = pd.read_csv(f"{TAB}/backcast.csv")
    if len(bc):
        f, ax = plt.subplots(figsize=(6.8, 3.0))
        x = np.arange(len(bc))
        ax.errorbar(x, bc.pred_mid,
                    yerr=[bc.pred_mid - bc[["pred_low", "pred_high"]].min(axis=1),
                          bc[["pred_low", "pred_high"]].max(axis=1) - bc.pred_mid],
                    fmt="o", color=MUT, capsize=4, label="predicted (range)")
        ax.scatter(x, bc.actual, color="#b5561f", zorder=5, s=45, label="actual")
        for i, r in enumerate(bc.itertuples()):
            ax.annotate(f"{r.error_pp:+.1f}", (i, max(r.actual, r.pred_mid)),
                        xytext=(0, 9), textcoords="offset points", ha="center",
                        fontsize=7.5, color=INK)
        ax.set_xticks(x)
        ax.set_xticklabels([f"{r.dimension}\n{r.held_out_wave}" for r in bc.itertuples()],
                           fontsize=8)
        ax.set_ylabel("% of adults"); ax.set_ylim(0, 108)
        ax.set_title("Self-test: hide a wave, predict it, compare (error in pp)",
                     loc="left", fontweight="bold", color=INK)
        ax.legend(frameon=False, fontsize=8, loc="lower left")
        f.tight_layout(); f.savefig(f"{FIG}/fig4_backcast.png"); plt.close(f)

    # ---- Fig 5: every cohort projected to 2036 ---------------------------
    # One panel. x = birth cohort, y = %. The three dimensions sit in three
    # separate bands (practice ~10-20, believing ~60-80, belonging ~85-96) so
    # they do not collide. For each cohort: open circle = where it stood in
    # 2017, shaded band + filled marker = where it is projected for 2036.
    if cf is not None and len(cf):
        f, ax = plt.subplots(figsize=(12.6, 5.0))
        for dim, dcol in COL.items():
            lo_c, hi_c = f"{dim}_2036_low", f"{dim}_2036_high"
            if lo_c not in cf:
                continue
            d = cf.dropna(subset=[lo_c]).sort_values("cohort").reset_index(drop=True)
            x = np.arange(len(d))
            ax.fill_between(x, d[lo_c], d[hi_c], color=dcol, alpha=.22, zorder=2)
            mid = (d[lo_c] + d[hi_c]) / 2
            ax.plot(x, mid, "-", color=dcol, lw=2.2, zorder=3)
            seen = d[f"{dim}_last_obs"].notna()
            ax.plot(x[seen], d.loc[seen, f"{dim}_last_obs"], "o", ms=7, mfc="white",
                    mec=dcol, mew=2.0, ls="--", color=dcol, lw=1.2, alpha=.85, zorder=4)
            ax.plot(x[~seen], mid[~seen], "D", ms=7, color=dcol, alpha=.55, zorder=4)
            ax.annotate(dim.capitalize(), (x[-1], mid.iloc[-1]), xytext=(10, 0),
                        textcoords="offset points", color=dcol, fontsize=10,
                        fontweight="bold", va="center")
            for i in (0, len(d) - 1):
                ax.annotate(f"{mid.iloc[i]:.0f}", (x[i], mid.iloc[i]), xytext=(0, -14),
                            textcoords="offset points", ha="center", fontsize=7.5,
                            color=dcol)
        d0 = cf.sort_values("cohort").reset_index(drop=True)
        ax.set_xticks(np.arange(len(d0)))
        ax.set_xticklabels([f"{int(r.cohort)}s\n{int(r.age_in_2036)}"
                            for r in d0.itertuples()], fontsize=9)
        ax.set_xlim(-.4, len(d0) - .4 + 1.0)
        ax.set_ylim(0, 100)
        ax.set_xlabel("Birth cohort  /  age that cohort reaches in 2036", fontsize=9)
        ax.set_ylabel("% of adults in that cohort")
        ax.set_title("Projected to 2036, cohort by cohort",
                     loc="left", fontweight="bold", color=INK, fontsize=12)
        dim_leg = [Line2D([], [], color=COL[d], lw=3, label=d.capitalize())
                   for d in DIMS]
        l1 = ax.legend(handles=dim_leg, frameon=False, fontsize=9.5,
                       loc="upper left", bbox_to_anchor=(1.015, 1.0),
                       title="Dimension", title_fontsize=9.5)
        l1._legend_box.align = "left"
        ax.add_artist(l1)
        leg = [Line2D([], [], color="#777", marker="o", ls="--", mfc="white",
                      mew=2.0, ms=7, label="observed in 2017"),
               Line2D([], [], color="#777", lw=2.2, label="projected 2036 (mid)"),
               Patch(facecolor="#777", alpha=.22, label="2036 range of the two scenarios"),
               Line2D([], [], color="#777", marker="D", ls="", ms=7, alpha=.55,
                      label="too young to have been surveyed")]
        l2 = ax.legend(handles=leg, frameon=False, fontsize=8.6, ncol=1,
                       loc="upper left", bbox_to_anchor=(1.015, .70))
        l2._legend_box.align = "left"
        ax.text(1.015, .30,
                "Not shown:\n"
                "cohorts born before 1950\n"
                "(over 85 in 2036), and\n"
                "cohorts born after 2018\n"
                "(not yet adults).",
                transform=ax.transAxes, fontsize=8.2, color=MUT, va="top")
        f.tight_layout(rect=[0, 0, .775, 1])
        f.savefig(f"{FIG}/fig5_cohort_forecast.png"); plt.close(f)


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

    cf = cohort_forecast(ct); cf.to_csv(f"{TAB}/cohort_forecast_2036.csv", index=False)
    print("\n--- EACH COHORT PROJECTED TO 2036 ---")
    print(cf.to_string(index=False))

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
    charts(wv, ct, fc, cf)
    print(f"\nwritten: {TAB} and {FIG}")

if __name__ == "__main__":
    main()
