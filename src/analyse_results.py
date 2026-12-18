#!/usr/bin/env python3
"""Reproduce all RQ1-RQ3 tables, 221 statistical tests with Holm-Bonferroni
corrections, Figures 1-6, and report/appendix.md.

Inputs:
  data/change_table.csv   (from src/classify_authors.py)
  data/commit_table.csv   (from src/classify_commits.py)

Outputs in figures/:
  fig1_distribution_and_cleaning.png
  fig2_author_groups_and_ai.png
  fig3_diff_and_comments_by_group.png
  fig4_diff_vs_comments_scatter.png
  fig5_iterative_reviews.png
  fig6_merged_vs_abandoned.png
  before_after_ci_cleaning.csv
  summary_stats.csv
  rq1_spearman.csv
  rq2_group_summary.csv
  rq2_mannwhitney.csv
  rq2_spearman.csv
  rq2_commit_mannwhitney.csv
  rq2_bot_account_mannwhitney.csv
  rq3_iterative_summary.csv
  rq3_iterative_mannwhitney.csv
  rq3_spearman.csv
  rq3_status_mannwhitney.csv
  holm_summary.csv
  holm_changed.csv

Output in report/:
  appendix.md
"""

import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

BLUE = "#4c72b0"
ORANGE = "#dd8452"
GREEN = "#55a868"
RED = "#c44e52"
PURPLE = "#8172b3"
BROWN = "#937860"
LIGHT_RED = "#e89ca0"

GROUP_LABELS = {
    "human": "human",
    "release_proposal": "release and proposal bots",
    "coding_agent": "coding agent",
}


# ---------------------------------------------------------------------------
# Statistical helpers
# ---------------------------------------------------------------------------

def holm_adjust(pvals):
    pvals = np.asarray(pvals, dtype=float)
    n = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(n, dtype=float)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, max(prev, pvals[idx] * (n - rank)))
        adj[idx] = val
        prev = val
    return adj


def cliffs_magnitude(delta):
    d = abs(delta)
    if d < 0.147:
        return "negligible"
    if d < 0.33:
        return "small"
    if d < 0.474:
        return "medium"
    return "large"


def mw_test(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    res = stats.mannwhitneyu(a, b, alternative="two-sided", method="asymptotic")
    u = float(res.statistic)
    delta = 2.0 * u / (len(a) * len(b)) - 1.0
    return {
        "n_1": len(a),
        "n_2": len(b),
        "median_1": float(np.median(a)),
        "median_2": float(np.median(b)),
        "U": u,
        "p": float(res.pvalue),
        "cliffs_delta": delta,
        "magnitude": cliffs_magnitude(delta),
    }


def sp_test(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) < 3 or np.all(x == x[0]) or np.all(y == y[0]):
        return {"n": len(x), "rho": np.nan, "p": np.nan}
    r = stats.spearmanr(x, y)
    return {"n": len(x), "rho": float(r.statistic), "p": float(r.pvalue)}


def fmt_p(p):
    if pd.isna(p):
        return "n/a"
    if p < 0.001:
        return "< 0.001"
    return f"{p:.3f}"


def fmt_num(v):
    if float(v).is_integer():
        return f"{int(v):,}"
    return f"{v:,.1f}" if abs(v) >= 100 else f"{v:.2f}".rstrip("0").rstrip(".")


def fmt_u(u):
    if float(u).is_integer():
        return f"{int(u):,}"
    return f"{u:,.1f}"


def commit_subgroup(row):
    if row["commit_author_type"] == "human":
        return "human"
    name = str(row["commit_author_name"])
    if "Sword Nimi" in name or "Codex" in name:
        return "coding_agent"
    return "release_proposal"


# ---------------------------------------------------------------------------
# All 221 statistical tests + summary tables
# ---------------------------------------------------------------------------

def run_all_tests(ct, cm):
    cm = cm.copy()
    cm["author_subgroup"] = cm.apply(commit_subgroup, axis=1)

    families = {}

    # 1. RQ1 Spearman (24)
    rows = []
    for feat, flbl in [("patch_sets", "patch sets"), ("lines_changed", "lines changed"),
                       ("files_changed", "files changed"), ("days_open", "days open")]:
        for sname, sub in [("all", ct), ("merged", ct[ct.status == "merged"]),
                           ("abandoned", ct[ct.status == "abandoned"])]:
            for y, ylbl in [("total_primary_comments", "primary comments"),
                            ("human_comments", "human comments")]:
                res = sp_test(sub[feat], sub[y])
                rows.append({
                    "rq": "RQ1", "family": "RQ1 Spearman correlations",
                    "subset": sname, "feature": flbl, "target": ylbl,
                    "n": res["n"], "stat": res["rho"], "p": res["p"],
                    "desc": f"{sname}, {flbl} against {ylbl}",
                })
    families["RQ1 Spearman correlations"] = rows

    # 2. RQ2 change-level MW (36)
    rows = []
    for sname, sub in [("All", ct), ("Merged", ct[ct.status == "merged"]),
                       ("Abandoned", ct[ct.status == "abandoned"])]:
        for g1, g2 in [("coding_agent", "human"),
                       ("release_proposal", "human"),
                       ("coding_agent", "release_proposal")]:
            a = sub[sub.owner_group == g1]
            b = sub[sub.owner_group == g2]
            for var, vlbl in [("lines_changed", "lines changed"),
                              ("files_changed", "files changed"),
                              ("total_primary_comments", "primary comments"),
                              ("human_comments", "human comments")]:
                res = mw_test(a[var], b[var])
                rows.append({
                    "rq": "RQ2", "family": "RQ2 change-level Mann-Whitney U",
                    "subset": sname,
                    "comparison": f"{GROUP_LABELS[g1]} vs {GROUP_LABELS[g2]}",
                    "variable": vlbl,
                    "stat": res["cliffs_delta"],
                    "desc": f"{sname.lower()}, {GROUP_LABELS[g1]} vs {GROUP_LABELS[g2]}, {vlbl}",
                    **res,
                })
    families["RQ2 change-level Mann-Whitney U"] = rows

    # 3. RQ2 Spearman (36)
    rows = []
    for sname, sub in [("All", ct), ("Merged", ct[ct.status == "merged"]),
                       ("Abandoned", ct[ct.status == "abandoned"])]:
        for g in ["human", "release_proposal", "coding_agent"]:
            sg = sub[sub.owner_group == g]
            for x, xlbl in [("lines_changed", "lines changed"),
                            ("files_changed", "files changed")]:
                for y, ylbl in [("total_primary_comments", "primary comments"),
                                ("human_comments", "human comments")]:
                    res = sp_test(sg[x], sg[y])
                    rows.append({
                        "rq": "RQ2", "family": "RQ2 Spearman correlations",
                        "subset": sname, "group": GROUP_LABELS[g],
                        "x": xlbl, "y": ylbl,
                        "n": res["n"], "stat": res["rho"], "p": res["p"],
                        "desc": f"{sname.lower()}, {GROUP_LABELS[g]}, {xlbl} against {ylbl}",
                    })
    families["RQ2 Spearman correlations"] = rows

    # 4. RQ2 commit-level MW by subgroup (18)
    rows = []
    for scope_lbl, sc_df in [("all patch sets", cm),
                             ("current patch set only", cm[cm.is_current == True]),
                             ("rework patch sets only", cm[cm.kind == "REWORK"])]:
        for sname, sub in [("all", sc_df), ("merged", sc_df[sc_df.status == "merged"]),
                           ("abandoned", sc_df[sc_df.status == "abandoned"])]:
            h = sub[sub.author_subgroup == "human"]
            for bg in ["coding_agent", "release_proposal"]:
                b = sub[sub.author_subgroup == bg]
                res = mw_test(b["lines_changed"], h["lines_changed"])
                rows.append({
                    "rq": "RQ2", "family": "RQ2 commit-level Mann-Whitney U by subgroup",
                    "scope": scope_lbl, "subset": sname,
                    "bot_subgroup": GROUP_LABELS[bg],
                    "stat": res["cliffs_delta"],
                    "desc": f"{scope_lbl}, {sname}, {GROUP_LABELS[bg]} vs human, lines changed",
                    **res,
                })
    families["RQ2 commit-level Mann-Whitney U by subgroup"] = rows

    # 5. RQ2 commit-level MW by bot account (3)
    rows = []
    h_all = cm[cm.author_subgroup == "human"]
    for acct in ["Sword Nimi [coding agent]", "OpenStack Release Bot", "OpenStack Proposal Bot"]:
        b = cm[cm.commit_author_name == acct]
        res = mw_test(b["lines_changed"], h_all["lines_changed"])
        rows.append({
            "rq": "RQ2", "family": "RQ2 commit-level Mann-Whitney U by bot account",
            "account": acct, "stat": res["cliffs_delta"],
            "desc": f"all patch sets, {acct} vs human, lines changed",
            **res,
        })
    families["RQ2 commit-level Mann-Whitney U by bot account"] = rows

    # 6. RQ3 iterative MW (15)
    rows = []
    it_specs = [
        ("All", ct, "total_primary_comments", "primary comments"),
        ("All", ct, "human_comments", "human comments"),
        ("All", ct, "days_open", "days open"),
        ("All, at least 1 comment", ct[ct.total_primary_comments >= 1], "total_primary_comments", "primary comments"),
        ("Merged", ct[ct.status == "merged"], "total_primary_comments", "primary comments"),
        ("Merged", ct[ct.status == "merged"], "human_comments", "human comments"),
        ("Merged", ct[ct.status == "merged"], "days_open", "days open"),
        ("Merged, at least 1 comment", ct[(ct.status == "merged") & (ct.total_primary_comments >= 1)], "total_primary_comments", "primary comments"),
        ("Abandoned", ct[ct.status == "abandoned"], "total_primary_comments", "primary comments"),
        ("Abandoned", ct[ct.status == "abandoned"], "human_comments", "human comments"),
        ("Abandoned", ct[ct.status == "abandoned"], "days_open", "days open"),
        ("Abandoned, at least 1 comment", ct[(ct.status == "abandoned") & (ct.total_primary_comments >= 1)], "total_primary_comments", "primary comments"),
    ]
    for slbl, sub, var, vlbl in it_specs:
        res = mw_test(sub[sub.patch_sets >= 2][var], sub[sub.patch_sets == 1][var])
        rows.append({
            "rq": "RQ3", "family": "RQ3 iterative reviews, Mann-Whitney U",
            "subset": slbl, "comparison": "iterative (2 or more) vs single patch set",
            "variable": vlbl, "stat": res["cliffs_delta"],
            "desc": f"{slbl.lower()}, iterative vs single, {vlbl}",
            **res,
        })
    for lo1, hi1, lo2, hi2, clbl in [
        (2, 3, 1, 1, "patch sets 2 to 3 vs patch sets 1"),
        (4, 5, 2, 3, "patch sets 4 to 5 vs patch sets 2 to 3"),
        (6, 999999, 4, 5, "patch sets 6 or more vs patch sets 4 to 5"),
    ]:
        a = ct[(ct.patch_sets >= lo1) & (ct.patch_sets <= hi1)]["total_primary_comments"]
        b = ct[(ct.patch_sets >= lo2) & (ct.patch_sets <= hi2)]["total_primary_comments"]
        res = mw_test(a, b)
        rows.append({
            "rq": "RQ3", "family": "RQ3 iterative reviews, Mann-Whitney U",
            "subset": "All", "comparison": clbl,
            "variable": "primary comments", "stat": res["cliffs_delta"],
            "desc": f"all, {clbl}, primary comments",
            **res,
        })
    families["RQ3 iterative reviews, Mann-Whitney U"] = rows

    # 7. RQ3 patch sets Spearman (22 valid)
    rows = []
    for sname, sub in [("All", ct), ("Merged", ct[ct.status == "merged"]),
                       ("Abandoned", ct[ct.status == "abandoned"])]:
        for gkey, glbl in [("all", "all groups"), ("human", "human"),
                           ("release_proposal", "release and proposal bots"),
                           ("coding_agent", "coding agent")]:
            sg = sub if gkey == "all" else sub[sub.owner_group == gkey]
            for y, ylbl in [("total_primary_comments", "primary comments"),
                            ("human_comments", "human comments")]:
                res = sp_test(sg["patch_sets"], sg[y])
                if not pd.isna(res["p"]):
                    rows.append({
                        "rq": "RQ3", "family": "RQ3 patch sets, Spearman",
                        "subset": sname, "group": glbl, "x": "patch sets", "y": ylbl,
                        "n": res["n"], "stat": res["rho"], "p": res["p"],
                        "desc": f"{sname.lower()}, {glbl}, patch sets against {ylbl}",
                    })
    families["RQ3 patch sets, Spearman"] = rows

    # 8. RQ3 days open Spearman (35 valid)
    rows = []
    for sname, sub in [("All", ct), ("Merged", ct[ct.status == "merged"]),
                       ("Abandoned", ct[ct.status == "abandoned"])]:
        for gkey, glbl in [("all", "all groups"), ("human", "human"),
                           ("release_proposal", "release and proposal bots"),
                           ("coding_agent", "coding agent")]:
            sg = sub if gkey == "all" else sub[sub.owner_group == gkey]
            for y, ylbl in [("total_primary_comments", "primary comments"),
                            ("human_comments", "human comments"),
                            ("patch_sets", "patch sets")]:
                res = sp_test(sg["days_open"], sg[y])
                if not pd.isna(res["p"]):
                    rows.append({
                        "rq": "RQ3", "family": "RQ3 days open, Spearman",
                        "subset": sname, "group": glbl, "x": "days open", "y": ylbl,
                        "n": res["n"], "stat": res["rho"], "p": res["p"],
                        "desc": f"{sname.lower()}, {glbl}, days open against {ylbl}",
                    })
    families["RQ3 days open, Spearman"] = rows

    # 9. RQ3 merged vs abandoned MW (32)
    rows = []
    for cond_lbl, cond_df in [("All changes", ct),
                              ("At least 1 comment", ct[ct.total_primary_comments >= 1])]:
        for gkey, glbl in [("all", "all groups"), ("human", "human"),
                           ("coding_agent", "coding agent"),
                           ("release_proposal", "release and proposal bots")]:
            sg = cond_df if gkey == "all" else cond_df[cond_df.owner_group == gkey]
            ab = sg[sg.status == "abandoned"]
            me = sg[sg.status == "merged"]
            for var, vlbl in [("total_primary_comments", "primary comments"),
                              ("human_comments", "human comments"),
                              ("patch_sets", "patch sets"),
                              ("days_open", "days open")]:
                res = mw_test(ab[var], me[var])
                rows.append({
                    "rq": "RQ3", "family": "RQ3 merged vs abandoned, Mann-Whitney U",
                    "condition": cond_lbl, "group": glbl, "variable": vlbl,
                    "stat": res["cliffs_delta"],
                    "desc": f"{cond_lbl.lower()}, {glbl}, abandoned vs merged, {vlbl}",
                    **res,
                })
    families["RQ3 merged vs abandoned, Mann-Whitney U"] = rows

    # Within-table and global Holm-Bonferroni corrections
    all_tests = []
    for fname, items in families.items():
        adj = holm_adjust([x["p"] for x in items])
        for x, pa in zip(items, adj):
            x["p_holm_table"] = float(pa)
        all_tests.extend(items)

    global_adj = holm_adjust([x["p"] for x in all_tests])
    for x, pg in zip(all_tests, global_adj):
        x["p_holm_global"] = float(pg)

    return families, all_tests


def build_cleaning_table(ct):
    stages = [
        ("All comments, including CI messages", "comments_with_ci"),
        ("Without CI messages", "comments_no_ci_msgs"),
        ("Without CI messages and inline linters", "comments_no_linters"),
        ("Without CI messages, inline linters and bare CI triggers (primary count)", "total_primary_comments"),
    ]
    rows = []
    for label, col in stages:
        s = ct[col]
        rows.append({
            "stage": label,
            "changes": len(s),
            "comments": int(s.sum()),
            "mean": round(float(s.mean()), 2),
            "median": int(s.median()),
            "p90": int(np.percentile(s, 90)),
            "max": int(s.max()),
            "zero_changes": int((s == 0).sum()),
            "zero_pct": round(100.0 * (s == 0).mean(), 1),
        })
    return pd.DataFrame(rows)


def build_summary_stats(ct):
    cols = [
        "total_primary_comments", "human_comments", "ai_review_comments",
        "comments_with_ci", "patch_sets", "lines_changed", "files_changed", "days_open",
    ]
    rows = []
    for col in cols:
        s = ct[col]
        rows.append({
            "variable": col,
            "n": len(s),
            "total": round(float(s.sum()), 2),
            "mean": round(float(s.mean()), 2),
            "std": round(float(s.std()), 2),
            "median": round(float(s.median()), 2),
            "q1": round(float(s.quantile(0.25)), 2),
            "q3": round(float(s.quantile(0.75)), 2),
            "p90": round(float(s.quantile(0.90)), 2),
            "max": round(float(s.max()), 2),
            "zeros": int((s == 0).sum()),
        })
    return pd.DataFrame(rows)


def build_rq2_group_summary(ct):
    rows = []
    for sname, sub in [("all", ct), ("merged", ct[ct.status == "merged"]),
                       ("abandoned", ct[ct.status == "abandoned"])]:
        for g in ["human", "release_proposal", "coding_agent"]:
            x = sub[sub.owner_group == g]
            rows.append({
                "subset": sname,
                "group": GROUP_LABELS[g],
                "changes": len(x),
                "lines_median": float(x["lines_changed"].median()),
                "lines_q1": float(x["lines_changed"].quantile(0.25)),
                "lines_q3": float(x["lines_changed"].quantile(0.75)),
                "files_median": float(x["files_changed"].median()),
                "primary_median": float(x["total_primary_comments"].median()),
                "primary_mean": round(float(x["total_primary_comments"].mean()), 2),
                "human_median": float(x["human_comments"].median()),
                "human_mean": round(float(x["human_comments"].mean()), 2),
                "primary_total": int(x["total_primary_comments"].sum()),
                "human_total": int(x["human_comments"].sum()),
                "ai_total": int(x["ai_review_comments"].sum()),
                "zero_primary": int((x["total_primary_comments"] == 0).sum()),
            })
    return pd.DataFrame(rows)


def build_rq3_iterative_summary(ct):
    bins = [(1, 1, "1"), (2, 3, "2-3"), (4, 5, "4-5"), (6, 999999, "6+")]
    rows = []
    for sname, sub in [("all", ct), ("merged", ct[ct.status == "merged"]),
                       ("abandoned", ct[ct.status == "abandoned"])]:
        for lo, hi, blbl in bins:
            x = sub[(sub.patch_sets >= lo) & (sub.patch_sets <= hi)]
            per_ps = x["total_primary_comments"] / x["patch_sets"]
            rows.append({
                "subset": sname,
                "patch_set_bin": blbl,
                "changes": len(x),
                "primary_median": float(x["total_primary_comments"].median()),
                "primary_mean": round(float(x["total_primary_comments"].mean()), 2),
                "per_ps_median": round(float(per_ps.median()), 2),
                "per_ps_mean": round(float(per_ps.mean()), 2),
                "zero_pct": round(100.0 * (x["total_primary_comments"] == 0).mean(), 1),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Figures 1-6 (matching the report)
# ---------------------------------------------------------------------------

def set_log_plus1_ticks(ax, axis_name, ticks):
    axis = ax.xaxis if axis_name == "x" else ax.yaxis
    axis.set_major_locator(FixedLocator([t + 1 for t in ticks]))
    axis.set_major_formatter(FuncFormatter(lambda v, pos: f"{int(round(v - 1)):,}"))
    axis.set_minor_locator(NullLocator())


def set_log10_plus1_ticks(ax, axis_name, ticks):
    axis = ax.xaxis if axis_name == "x" else ax.yaxis
    axis.set_major_locator(FixedLocator([np.log10(t + 1) for t in ticks]))
    axis.set_major_formatter(FuncFormatter(lambda v, pos: f"{int(round(10 ** v - 1)):,}"))
    axis.set_minor_locator(NullLocator())


def draw_raw_boxplot(ax, series_list, positions, colors, widths=0.22,
                     hatches=None, showfliers=False):
    """Draw boxplots with quartiles and 1.5*IQR whiskers computed on raw counts,
    then mapped to log10(x + 1) coordinates."""
    bxp_stats = []
    for vals in series_list:
        arr = np.asarray(vals, dtype=float)
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        iqr = q3 - q1
        lo_bound = q1 - 1.5 * iqr
        hi_bound = q3 + 1.5 * iqr
        in_lo = arr[arr >= lo_bound]
        in_hi = arr[arr <= hi_bound]
        whislo = float(in_lo.min()) if len(in_lo) else float(q1)
        whishi = float(in_hi.max()) if len(in_hi) else float(q3)
        fliers = arr[(arr < whislo) | (arr > whishi)]
        bxp_stats.append({
            "med": np.log10(med + 1),
            "q1": np.log10(q1 + 1),
            "q3": np.log10(q3 + 1),
            "whislo": np.log10(whislo + 1),
            "whishi": np.log10(whishi + 1),
            "fliers": np.log10(fliers + 1) if showfliers else np.array([]),
        })
    bp = ax.bxp(
        bxp_stats,
        positions=positions,
        widths=widths,
        patch_artist=True,
        showfliers=showfliers,
        medianprops={"color": "black", "linewidth": 1.2},
        flierprops={"marker": ".", "markersize": 3.5, "alpha": 0.35,
                    "markerfacecolor": "#555555", "markeredgecolor": "#555555"},
    )
    hatches = hatches or [None] * len(colors)
    for box, c, h in zip(bp["boxes"], colors, hatches):
        box.set_facecolor(c)
        box.set_edgecolor("black")
        box.set_linewidth(0.9)
        if h:
            box.set_hatch(h)
    return bp


def fig1_distribution_and_cleaning(ct, out_path):
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2))
    prim = ct["total_primary_comments"].values

    # (a) Linear histogram capped at 50
    ax = axes[0, 0]
    capped = np.minimum(prim, 50)
    bins_lin = np.arange(-0.5, 51.5, 1.0)
    ax.hist(capped, bins=bins_lin, color=BLUE, edgecolor="white", linewidth=0.4)
    ax.set_title("Comments per closed change (values above 50 shown at 50)", fontsize=10.5)
    ax.set_xlabel("Comments per change (primary count, without CI)")
    ax.set_ylabel("Number of changes")
    ax.text(-0.08, 1.07, "(a)", transform=ax.transAxes, fontsize=11.5)

    # (b) Log-log histogram
    ax = axes[0, 1]
    bins_log = np.geomspace(1, max(prim) + 2, 36)
    ax.hist(prim + 1, bins=bins_log, color=BLUE, edgecolor="white", linewidth=0.4)
    ax.set_xscale("log")
    ax.set_yscale("log")
    set_log_plus1_ticks(ax, "x", [0, 1, 2, 4, 9, 19, 49, 99, 199, 499])
    ax.set_title("Same distribution on logarithmic axes", fontsize=10.5)
    ax.set_xlabel("Comments per change (comments + 1, log scale)")
    ax.set_ylabel("Number of changes (log scale)")
    ax.text(-0.08, 1.07, "(b)", transform=ax.transAxes, fontsize=11.5)

    # (c) Step histogram across 4 cleaning stages
    stages = [
        ("comments_with_ci", "All comments, including CI messages (54,596)", PURPLE, "-"),
        ("comments_no_ci_msgs", "Without CI messages (25,375)", ORANGE, "--"),
        ("comments_no_linters", "Without CI messages and inline linters (24,750)", BROWN, "-."),
        ("total_primary_comments", "Without CI messages, inline linters and bare CI triggers (primary) (22,416)", BLUE, "-"),
    ]
    ax = axes[1, 0]
    bins_c = np.geomspace(1, ct["comments_with_ci"].max() + 2, 36)
    handles = []
    for col, lbl, color, ls in stages:
        _, _, patches = ax.hist(
            ct[col].values + 1, bins=bins_c, histtype="step",
            color=color, linestyle=ls, linewidth=1.6, label=lbl,
        )
        handles.append(patches[0])
    ax.set_xscale("log")
    ax.set_yscale("log")
    set_log_plus1_ticks(ax, "x", [0, 1, 2, 4, 9, 19, 49, 99, 199, 499, 999])
    ax.set_title("Distribution at each cleaning stage", fontsize=10.5)
    ax.set_xlabel("Comments per change (comments + 1, log scale)")
    ax.set_ylabel("Number of changes (log scale)")
    ax.text(-0.08, 1.07, "(c)", transform=ax.transAxes, fontsize=11.5)

    # (d) CCDF long tail across 4 cleaning stages
    ax = axes[1, 1]
    n = len(ct)
    for col, lbl, color, ls in stages:
        vals = np.sort(ct[col].values)
        uniq, idx = np.unique(vals, return_index=True)
        ccdf = (n - idx) / n
        ax.step(uniq + 1, ccdf, where="post", color=color, linestyle=ls, linewidth=1.6)
    ax.set_xscale("log")
    ax.set_yscale("log")
    set_log_plus1_ticks(ax, "x", [0, 1, 2, 4, 9, 19, 49, 99, 199, 499, 999])
    ax.grid(True, which="both", alpha=0.22)
    ax.set_title("Long tail at each cleaning stage", fontsize=10.5)
    ax.set_xlabel("Comments per change, k (k + 1, log scale)")
    ax.set_ylabel("Share of changes with at least k comments (log scale)")
    ax.text(-0.08, 1.07, "(d)", transform=ax.transAxes, fontsize=11.5)

    fig.legend(
        handles=handles,
        labels=[s[1] for s in stages],
        loc="lower center",
        ncol=2,
        frameon=False,
        fontsize=9.2,
        bbox_to_anchor=(0.5, 0.01),
    )
    fig.tight_layout(rect=[0, 0.08, 1, 1])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def fig2_author_groups_and_ai(ct, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6), gridspec_kw={"width_ratios": [1.05, 1.0]})

    # Left: horizontal bar of human vs AI review comments
    ax = axes[0]
    h_tot = int(ct["human_comments"].sum())
    ai_tot = int(ct["ai_review_comments"].sum())
    tot = h_tot + ai_tot
    labels = [
        "AI review comments (review agent, coding agent,\nautomated reviews, teim-ci LLM reviews, KIRO)",
        "Human comments",
    ]
    vals = [ai_tot, h_tot]
    colors = [RED, GREEN]
    bars = ax.barh(labels, vals, color=colors, height=0.58)
    for bar, v in zip(bars, vals):
        ax.text(v + 350, bar.get_y() + bar.get_height() / 2,
                f"{v:,} ({100.0 * v / tot:.1f}%)", va="center", fontsize=9.5)
    ax.set_xlim(0, max(vals) * 1.46)
    ax.set_xlabel("Primary comments")
    ax.set_title(f"Primary comments by author group (n = {tot:,})", fontsize=11)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)

    # Right: stacked bar of AI review comments by change owner
    ax = axes[1]
    groups = [
        ("human", f"Human-owned\nchanges\n(n = {int((ct.owner_group=='human').sum()):,})"),
        ("release_proposal", f"Release/proposal\nbot changes\n(n = {int((ct.owner_group=='release_proposal').sum()):,})"),
        ("coding_agent", f"Coding agent\nchanges\n(n = {int((ct.owner_group=='coding_agent').sum()):,})"),
    ]
    bot_vals = [int(ct[ct.owner_group == g]["ai_bot_comments"].sum()) for g, _ in groups]
    kiro_vals = [int(ct[ct.owner_group == g]["ai_kiro_comments"].sum()) for g, _ in groups]
    x = np.arange(len(groups))
    ax.bar(x, bot_vals, width=0.55, color=RED, label="AI review comments from bot accounts")
    ax.bar(x, kiro_vals, width=0.55, bottom=bot_vals, color=LIGHT_RED, label="KIRO comments from human accounts")

    for i, (bv, kv) in enumerate(zip(bot_vals, kiro_vals)):
        tot_i = bv + kv
        ax.text(i, tot_i + 35, f"{tot_i:,}", ha="center", va="bottom", fontsize=9.5)
        if bv >= 200:
            ax.text(i, bv / 2, f"{bv:,}", ha="center", va="center", color="white", fontsize=9)
        if kv >= 100:
            ax.text(i, bv + kv / 2, f"{kv:,}", ha="center", va="center", color="black", fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in groups], fontsize=9.2)
    ax.set_ylim(0, max(b + k for b, k in zip(bot_vals, kiro_vals)) * 1.35)
    ax.set_ylabel("AI review comments (primary count)")
    ax.set_title("AI review comments by change owner", fontsize=11)
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def fig3_diff_and_comments_by_group(ct, out_path):
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.4))
    order = [("human", "human", BLUE),
             ("release_proposal", "release/proposal\nbots", GREEN),
             ("coding_agent", "coding agent", RED)]

    # (a) Diff size
    ax = axes[0]
    series = [ct[ct.owner_group == g]["lines_changed"].values for g, _, _ in order]
    colors = [c for _, _, c in order]
    pos = [1, 2, 3]
    vp = ax.violinplot([np.log10(s + 1) for s in series], positions=pos,
                       showextrema=False, widths=0.78)
    for body, c in zip(vp["bodies"], colors):
        body.set_facecolor(c)
        body.set_alpha(0.32)
    draw_raw_boxplot(ax, series, pos, colors, widths=0.22, showfliers=False)
    set_log10_plus1_ticks(ax, "y", [0, 1, 10, 100, 1000, 10000, 100000])
    ax.set_xticks(pos)
    ax.set_xticklabels([
        f"{lbl}\n(n={len(s):,}, median {int(np.median(s)):,})"
        for (_, lbl, _), s in zip(order, series)
    ], fontsize=9)
    ax.set_ylabel("Lines changed (added + deleted), log(x + 1) scale")
    ax.set_title("Diff size by author group, all closed changes", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25)
    ax.text(-0.08, 1.05, "(a)", transform=ax.transAxes, fontsize=11.5)

    # (b) Primary vs human-only comments
    ax = axes[1]
    all_series, all_pos, all_colors, all_hatches = [], [], [], []
    group_centers = [1.0, 2.3, 3.6]
    offset = 0.21
    xlabels = []
    for cx, (g, lbl, c) in zip(group_centers, order):
        sub = ct[ct.owner_group == g]
        p_vals = sub["total_primary_comments"].values
        h_vals = sub["human_comments"].values
        all_series.extend([p_vals, h_vals])
        all_pos.extend([cx - offset, cx + offset])
        all_colors.extend([c, c])
        all_hatches.extend([None, "///"])
        xlabels.append(
            f"{lbl}\n(n={len(sub):,})\nmedian {int(np.median(p_vals))} primary,\n{int(np.median(h_vals))} human-only"
        )
    vp = ax.violinplot([np.log10(s + 1) for s in all_series], positions=all_pos,
                       showextrema=False, widths=0.36)
    for body, c, h in zip(vp["bodies"], all_colors, all_hatches):
        body.set_facecolor(c)
        body.set_alpha(0.28)
        if h:
            body.set_edgecolor(c)
            body.set_hatch(h)
    draw_raw_boxplot(ax, all_series, all_pos, all_colors, widths=0.17,
                     hatches=all_hatches, showfliers=False)
    for sep in [1.65, 2.95]:
        ax.axvline(sep, color="#cccccc", linestyle=":", linewidth=0.9)
    set_log10_plus1_ticks(ax, "y", [0, 1, 2, 5, 10, 20, 50, 100, 200, 500])
    ax.set_ylim(-0.08, np.log10(1600))
    ax.set_xticks(group_centers)
    ax.set_xticklabels(xlabels, fontsize=8.6)
    ax.set_ylabel("Comments per change, log(x + 1) scale")
    ax.set_title("Primary comments and human-only comments by author group", fontsize=10.5)
    ax.legend(
        handles=[
            Patch(facecolor="#888888", edgecolor="black", label="Primary comments (human and AI review)"),
            Patch(facecolor="#cccccc", edgecolor="black", hatch="///", label="Human-only comments"),
        ],
        loc="upper center",
        frameon=False,
        fontsize=8.8,
    )
    ax.grid(axis="y", alpha=0.25)
    ax.text(-0.08, 1.05, "(b)", transform=ax.transAxes, fontsize=11.5)

    fig.suptitle("RQ2: diff size and comment volume by author group of the change", fontsize=12)
    fig.text(
        0.5, 0.01,
        "Boxes show quartiles; whiskers reach the most extreme value within 1.5 IQR, computed on raw counts; violins show the full distribution.",
        ha="center", fontsize=8.5, color="#333333",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def fig4_diff_vs_comments_scatter(ct, out_path, seed=20261116):
    rng = np.random.default_rng(seed)
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.6), sharex=True, sharey=True)
    panels = [
        ("human", "Human changes", BLUE),
        ("release_proposal", "Release/proposal bot changes", GREEN),
        ("coding_agent", "Coding agent changes", RED),
    ]
    bins = [0, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10 ** 7]
    xmax = ct["lines_changed"].max()

    for ax, (g, title, color) in zip(axes, panels):
        sub = ct[ct.owner_group == g]
        for status, marker, alpha, col in [("merged", "o", 0.30, color),
                                           ("abandoned", "x", 0.55, "#444444")]:
            s = sub[sub.status == status]
            jx = (s["lines_changed"].values + 1) * rng.uniform(0.92, 1.08, len(s))
            jy = (s["total_primary_comments"].values + 1) * rng.uniform(0.92, 1.08, len(s))
            ax.scatter(jx, jy, s=11, marker=marker, alpha=alpha, color=col,
                       label=f"{status} (n={len(s)})", linewidths=0.7)

        centres, meds = [], []
        for lo, hi in zip(bins[:-1], bins[1:]):
            s = sub[(sub["lines_changed"] >= lo) & (sub["lines_changed"] < hi)]
            if len(s) >= 5:
                centres.append(np.sqrt((lo + 1) * (min(hi, xmax) + 1)))
                meds.append(s["total_primary_comments"].median() + 1)
        ax.plot(centres, meds, color="black", marker="s", ms=3.8, lw=1.3,
                label="median comments per bin (bins with 5+ changes)")

        rho = stats.spearmanr(sub["lines_changed"], sub["total_primary_comments"]).statistic
        ax.set_xscale("log")
        ax.set_yscale("log")
        set_log_plus1_ticks(ax, "x", [0, 1, 9, 99, 999, 9999, 99999])
        set_log_plus1_ticks(ax, "y", [0, 1, 2, 4, 9, 19, 49, 99, 199, 499])
        ax.set_title(f"{title} (n={len(sub)})\nSpearman rho = {rho:.2f}", fontsize=10.5)
        ax.set_xlabel("Lines changed (added + deleted), log(x + 1) scale")
        ax.legend(fontsize=7.6, loc="upper left")
        ax.grid(True, alpha=0.25)

    axes[0].set_ylabel("Primary comments per change, log(x + 1) scale")
    fig.suptitle("RQ2: diff size and comment volume by author group (points jittered)", fontsize=11.5)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def fig5_iterative_reviews(ct, out_path):
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.5))
    bins = [(1, 1, "1"), (2, 3, "2-3"), (4, 5, "4-5"), (6, 999999, "6+")]

    # Left: grouped boxplot of primary comments by patch-set bin
    ax = axes[0]
    series, pos, colors = [], [], []
    xlabels = []
    centers = [1, 2, 3, 4]
    for cx, (lo, hi, blbl) in zip(centers, bins):
        m = ct[(ct.status == "merged") & (ct.patch_sets >= lo) & (ct.patch_sets <= hi)]["total_primary_comments"].values
        a = ct[(ct.status == "abandoned") & (ct.patch_sets >= lo) & (ct.patch_sets <= hi)]["total_primary_comments"].values
        series.extend([m, a])
        pos.extend([cx - 0.19, cx + 0.19])
        colors.extend([BLUE, ORANGE])
        xlabels.append(f"{blbl}\n({len(m):,} / {len(a):,})")
    draw_raw_boxplot(ax, series, pos, colors, widths=0.33, showfliers=True)
    set_log10_plus1_ticks(ax, "y", [0, 1, 2, 4, 9, 19, 49, 99, 199, 499])
    ax.set_xticks(centers)
    ax.set_xticklabels(xlabels, fontsize=8.5)
    ax.set_xlabel("Patch sets (merged / abandoned changes)\nBoxes show quartiles; whiskers within 1.5 IQR on raw counts", fontsize=8.3)
    ax.set_ylabel("Primary comments per change, log(x + 1) scale")
    ax.set_title("Comments by number of patch sets", fontsize=10.5)
    ax.legend(handles=[Patch(facecolor=BLUE, label="merged"),
                       Patch(facecolor=ORANGE, label="abandoned")],
              loc="upper left", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)

    # Centre: comments per patch set (median & mean)
    ax = axes[1]
    x = np.arange(len(bins))
    for status, col, marker, dx in [("merged", BLUE, "o", -0.04), ("abandoned", ORANGE, "s", 0.04)]:
        meds, means = [], []
        for lo, hi, _ in bins:
            sub = ct[(ct.status == status) & (ct.patch_sets >= lo) & (ct.patch_sets <= hi)]
            per = sub["total_primary_comments"] / sub["patch_sets"]
            meds.append(per.median())
            means.append(per.mean())
        ax.plot(x + dx, meds, color=col, marker=marker, lw=1.6, label=f"{status}, median")
        ax.plot(x + dx, means, color=col, marker=marker, lw=1.4, ls="--", alpha=0.6, label=f"{status}, mean")
    ax.set_xticks(x)
    ax.set_xticklabels([b[2] for b in bins])
    ax.set_ylim(0, 2.45)
    ax.set_xlabel("Patch sets")
    ax.set_ylabel("Primary comments per patch set")
    ax.set_title("Comments per patch set", fontsize=10.5)
    ax.legend(loc="lower right", fontsize=8.3)
    ax.grid(True, alpha=0.25)

    # Right: zero-comment share (%)
    ax = axes[2]
    m_z, a_z = [], []
    for lo, hi, _ in bins:
        m = ct[(ct.status == "merged") & (ct.patch_sets >= lo) & (ct.patch_sets <= hi)]
        a = ct[(ct.status == "abandoned") & (ct.patch_sets >= lo) & (ct.patch_sets <= hi)]
        m_z.append(100.0 * (m["total_primary_comments"] == 0).mean())
        a_z.append(100.0 * (a["total_primary_comments"] == 0).mean())
    w = 0.36
    b1 = ax.bar(x - w / 2, m_z, width=w, color=BLUE, label="merged")
    b2 = ax.bar(x + w / 2, a_z, width=w, color=ORANGE, label="abandoned")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%",
                    ha="center", va="bottom", fontsize=8.2)
    ax.set_xticks(x)
    ax.set_xticklabels([b[2] for b in bins])
    ax.set_ylim(0, 100)
    ax.set_xlabel("Patch sets")
    ax.set_ylabel("Changes with no primary comments (%)")
    ax.set_title("Share of changes with no comments", fontsize=10.5)
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    fig.suptitle("Iterative reviews: patch sets and code review comments", fontsize=11.5)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def fig6_merged_vs_abandoned(ct, out_path):
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.4))
    panels = [
        ("All changes", ct, "total_primary_comments", "Primary comments per change, log(x + 1) scale"),
        ("Changes with at least 1 comment", ct[ct.total_primary_comments >= 1], "total_primary_comments", ""),
        ("All changes, human comments only", ct, "human_comments", "Human comments per change, log(x + 1) scale"),
    ]
    for ax, (title, sub, col, ylabel) in zip(axes, panels):
        m = sub[sub.status == "merged"][col].values
        a = sub[sub.status == "abandoned"][col].values
        delta = mw_test(a, m)["cliffs_delta"]
        draw_raw_boxplot(ax, [m, a], [1, 2], [BLUE, ORANGE], widths=0.52, showfliers=True)
        set_log10_plus1_ticks(ax, "y", [0, 1, 2, 4, 9, 19, 49, 99, 199, 499])
        ax.set_ylim(-0.08, np.log10(620))
        ax.set_xticks([1, 2])
        ax.set_xticklabels([
            f"merged\n(n={len(m):,})\nmedian {int(np.median(m))}",
            f"abandoned\n(n={len(a):,})\nmedian {int(np.median(a))}",
        ], fontsize=9)
        ax.set_title(f"{title}\nCliff's delta = {delta:.2f}", fontsize=10.5)
        if ylabel:
            ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=0.25)

    fig.suptitle("Comment volume of merged and abandoned changes", fontsize=11.5)
    fig.text(
        0.5, 0.01,
        "Boxes show quartiles; whiskers reach the most extreme value within 1.5 IQR, computed on raw counts; dots are values beyond the whiskers.",
        ha="center", fontsize=8.5, color="#333333",
    )
    fig.tight_layout(rect=[0, 0.05, 1, 0.93])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Appendix Markdown generator
# ---------------------------------------------------------------------------

def write_appendix(families, all_tests, path):
    lines = [
        "# Appendix: Full Statistical Test Tables",
        "",
        "Generated automatically by `src/analyse_results.py` from `data/change_table.csv` and `data/commit_table.csv` "
        "(primary baseline: 22,416 cleaned comments across 4,202 closed changes; 11,992 patch sets).",
        "",
    ]

    # Table A1: RQ1 Spearman
    lines += [
        "## Table A1. RQ1 Spearman Correlations",
        "",
        "Spearman correlations of change features with comments. Within-table Holm-adjusted p-values are in brackets.",
        "",
        "| Feature | All, primary | All, human | Merged, primary | Merged, human | Abandoned, primary | Abandoned, human |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    rq1_map = {(r["feature"], r["subset"], r["target"]): r for r in families["RQ1 Spearman correlations"]}
    for feat in ["patch sets", "lines changed", "files changed", "days open"]:
        cells = [feat]
        for s in ["all", "merged", "abandoned"]:
            for t in ["primary comments", "human comments"]:
                r = rq1_map[(feat, s, t)]
                cells.append(f"{r['stat']:.3f} ({fmt_p(r['p_holm_table'])})")
        lines.append("| " + " | ".join(cells) + " |")

    # Table A2: RQ2 change-level MW
    lines += [
        "",
        "## Table A2. RQ2 Change-Level Mann-Whitney U Tests",
        "",
        "All 36 comparisons across all, merged, and abandoned subsets (Holm-adjusted across all 36 tests).",
        "",
        "| Subset | Comparison | Variable | Medians | U | p | p (Holm) | Cliff's delta |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for r in families["RQ2 change-level Mann-Whitney U"]:
        lines.append(
            f"| {r['subset']} | {r['comparison']} | {r['variable']} | "
            f"{fmt_num(r['median_1'])} vs {fmt_num(r['median_2'])} | {fmt_u(r['U'])} | "
            f"{fmt_p(r['p'])} | {fmt_p(r['p_holm_table'])} | {r['cliffs_delta']:.2f} |"
        )

    # Table A3: RQ2 Spearman
    lines += [
        "",
        "## Table A3. RQ2 Spearman Correlations of Diff Size with Comments",
        "",
        "Within-table Holm-adjusted p-values across all 36 tests are in brackets.",
        "",
        "| Subset | Group | Changes | Lines vs primary | Lines vs human | Files vs primary | Files vs human |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ]
    rq2s_map = {(r["subset"], r["group"], r["x"], r["y"]): r for r in families["RQ2 Spearman correlations"]}
    for s in ["All", "Merged", "Abandoned"]:
        for g in ["human", "release and proposal bots", "coding agent"]:
            n = rq2s_map[(s, g, "lines changed", "primary comments")]["n"]
            cells = [s, g, f"{n:,}"]
            for x in ["lines changed", "files changed"]:
                for y in ["primary comments", "human comments"]:
                    r = rq2s_map[(s, g, x, y)]
                    cells.append(f"{r['stat']:.3f} ({fmt_p(r['p_holm_table'])})")
            lines.append("| " + " | ".join(cells) + " |")

    # Table A4: RQ2 commit-level MW
    lines += [
        "",
        "## Table A4. RQ2 Commit-Level Diff Size Mann-Whitney U Tests",
        "",
        "Diff size by git author subgroup against human commits (Holm-adjusted across all 18 tests).",
        "",
        "| Patch sets, subset | Bot subgroup | Commits (bot vs human) | Median lines | U | p | p (Holm) | Cliff's delta |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for r in families["RQ2 commit-level Mann-Whitney U by subgroup"]:
        lines.append(
            f"| {r['scope']}, {r['subset']} | {r['bot_subgroup']} | "
            f"{r['n_1']:,} vs {r['n_2']:,} | {fmt_num(r['median_1'])} vs {fmt_num(r['median_2'])} | "
            f"{fmt_u(r['U'])} | {fmt_p(r['p'])} | {fmt_p(r['p_holm_table'])} | {r['cliffs_delta']:.2f} |"
        )

    # Table A5: RQ3 iterative MW
    lines += [
        "",
        "## Table A5. RQ3 Iterative Review Mann-Whitney U Tests",
        "",
        "| Subset | Comparison | Variable | Medians | U | p | p (Holm) | Cliff's delta |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for r in families["RQ3 iterative reviews, Mann-Whitney U"]:
        lines.append(
            f"| {r['subset']} | {r['comparison']} | {r['variable']} | "
            f"{fmt_num(r['median_1'])} vs {fmt_num(r['median_2'])} | {fmt_u(r['U'])} | "
            f"{fmt_p(r['p'])} | {fmt_p(r['p_holm_table'])} | {r['cliffs_delta']:.2f} |"
        )

    # Table A6: RQ3 Spearman (patch sets & days open)
    lines += [
        "",
        "## Table A6. RQ3 Spearman Correlations for Patch Sets and Days Open",
        "",
        "Within-family Holm-adjusted p-values are in brackets (22 valid patch-set tests; 35 valid days-open tests).",
        "",
        "| Subset | Group | Changes | Patch sets vs primary | Patch sets vs human | Days open vs primary | Days open vs human | Days open vs patch sets |",
        "| --- | --- | ---: | --- | --- | --- | --- | --- |",
    ]
    ps_map = {(r["subset"], r["group"], r["y"]): r for r in families["RQ3 patch sets, Spearman"]}
    dy_map = {(r["subset"], r["group"], r["y"]): r for r in families["RQ3 days open, Spearman"]}
    for s in ["All", "Merged", "Abandoned"]:
        for g in ["all groups", "human", "release and proposal bots", "coding agent"]:
            r_dy_p = dy_map.get((s, g, "primary comments"))
            n = r_dy_p["n"] if r_dy_p else 0
            def cell(m, key):
                r = m.get(key)
                return f"{r['stat']:.3f} ({fmt_p(r['p_holm_table'])})" if r else "n/a"
            lines.append(
                f"| {s} | {g} | {n:,} | "
                f"{cell(ps_map, (s, g, 'primary comments'))} | "
                f"{cell(ps_map, (s, g, 'human comments'))} | "
                f"{cell(dy_map, (s, g, 'primary comments'))} | "
                f"{cell(dy_map, (s, g, 'human comments'))} | "
                f"{cell(dy_map, (s, g, 'patch sets'))} |"
            )

    # Table A7: RQ3 merged vs abandoned MW
    lines += [
        "",
        "## Table A7. RQ3 Abandoned vs Merged Mann-Whitney U Tests",
        "",
        "Cliff's delta is positive when abandoned changes have larger values (Holm-adjusted across all 32 tests).",
        "",
        "| Condition | Group | Variable | Abandoned vs merged | Medians | p | p (Holm) | Cliff's delta |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for r in families["RQ3 merged vs abandoned, Mann-Whitney U"]:
        lines.append(
            f"| {r['condition']} | {r['group']} | {r['variable']} | "
            f"{r['n_1']:,} vs {r['n_2']:,} | {fmt_num(r['median_1'])} vs {fmt_num(r['median_2'])} | "
            f"{fmt_p(r['p'])} | {fmt_p(r['p_holm_table'])} | {r['cliffs_delta']:.2f} |"
        )

    # Table A8: Holm summary
    lines += [
        "",
        "## Table A8. Holm-Bonferroni Multiple-Testing Summary (alpha = 0.05)",
        "",
        "| Family of tests | Tests | Significant raw | Significant Holm (table) | Significant Holm (global) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    tot_n = tot_r = tot_t = tot_g = 0
    for fname, items in families.items():
        n = len(items)
        sr = sum(x["p"] < 0.05 for x in items)
        st = sum(x["p_holm_table"] < 0.05 for x in items)
        sg = sum(x["p_holm_global"] < 0.05 for x in items)
        tot_n += n; tot_r += sr; tot_t += st; tot_g += sg
        lines.append(f"| {fname} | {n} | {sr} | {st} | {sg} |")
    lines.append(f"| **All tables** | **{tot_n}** | **{tot_r}** | **{tot_t}** | **{tot_g}** |")

    # Table A9: Tests whose significance changes after Holm
    lines += [
        "",
        "## Table A9. Tests Changing Significance After Holm-Bonferroni Correction",
        "",
        "| RQ | Test | Statistic | p | p (Holm, table) | p (Holm, global) |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    changed = [x for x in all_tests if x["p"] < 0.05 and (x["p_holm_table"] >= 0.05 or x["p_holm_global"] >= 0.05)]
    for x in changed:
        lines.append(
            f"| {x['rq']} | {x['desc']} | {x['stat']:.3f} | "
            f"{fmt_p(x['p'])} | {fmt_p(x['p_holm_table'])} | {fmt_p(x['p_holm_global'])} |"
        )

    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--change-table", default="data/change_table.csv")
    p.add_argument("--commit-table", default="data/commit_table.csv")
    p.add_argument("--fig-dir", default="figures")
    p.add_argument("--appendix", default="report/appendix.md")
    args = p.parse_args()

    os.makedirs(args.fig_dir, exist_ok=True)
    ct = pd.read_csv(args.change_table)
    cm = pd.read_csv(args.commit_table)

    # Tables
    build_cleaning_table(ct).to_csv(os.path.join(args.fig_dir, "before_after_ci_cleaning.csv"), index=False)
    build_summary_stats(ct).to_csv(os.path.join(args.fig_dir, "summary_stats.csv"), index=False)
    build_rq2_group_summary(ct).to_csv(os.path.join(args.fig_dir, "rq2_group_summary.csv"), index=False)
    build_rq3_iterative_summary(ct).to_csv(os.path.join(args.fig_dir, "rq3_iterative_summary.csv"), index=False)

    families, all_tests = run_all_tests(ct, cm)
    pd.DataFrame(families["RQ1 Spearman correlations"]).to_csv(os.path.join(args.fig_dir, "rq1_spearman.csv"), index=False)
    pd.DataFrame(families["RQ2 change-level Mann-Whitney U"]).to_csv(os.path.join(args.fig_dir, "rq2_mannwhitney.csv"), index=False)
    pd.DataFrame(families["RQ2 Spearman correlations"]).to_csv(os.path.join(args.fig_dir, "rq2_spearman.csv"), index=False)
    pd.DataFrame(families["RQ2 commit-level Mann-Whitney U by subgroup"]).to_csv(os.path.join(args.fig_dir, "rq2_commit_mannwhitney.csv"), index=False)
    pd.DataFrame(families["RQ2 commit-level Mann-Whitney U by bot account"]).to_csv(os.path.join(args.fig_dir, "rq2_bot_account_mannwhitney.csv"), index=False)
    pd.DataFrame(families["RQ3 iterative reviews, Mann-Whitney U"]).to_csv(os.path.join(args.fig_dir, "rq3_iterative_mannwhitney.csv"), index=False)
    pd.DataFrame(families["RQ3 patch sets, Spearman"] + families["RQ3 days open, Spearman"]).to_csv(os.path.join(args.fig_dir, "rq3_spearman.csv"), index=False)
    pd.DataFrame(families["RQ3 merged vs abandoned, Mann-Whitney U"]).to_csv(os.path.join(args.fig_dir, "rq3_status_mannwhitney.csv"), index=False)

    holm_rows = []
    for fname, items in families.items():
        holm_rows.append({
            "family": fname,
            "tests": len(items),
            "sig_raw": sum(x["p"] < 0.05 for x in items),
            "sig_holm_table": sum(x["p_holm_table"] < 0.05 for x in items),
            "sig_holm_global": sum(x["p_holm_global"] < 0.05 for x in items),
        })
    pd.DataFrame(holm_rows).to_csv(os.path.join(args.fig_dir, "holm_summary.csv"), index=False)
    changed = [x for x in all_tests if x["p"] < 0.05 and (x["p_holm_table"] >= 0.05 or x["p_holm_global"] >= 0.05)]
    pd.DataFrame(changed).to_csv(os.path.join(args.fig_dir, "holm_changed.csv"), index=False)

    # Figures 1-6
    fig1_distribution_and_cleaning(ct, os.path.join(args.fig_dir, "fig1_distribution_and_cleaning.png"))
    fig2_author_groups_and_ai(ct, os.path.join(args.fig_dir, "fig2_author_groups_and_ai.png"))
    fig3_diff_and_comments_by_group(ct, os.path.join(args.fig_dir, "fig3_diff_and_comments_by_group.png"))
    fig4_diff_vs_comments_scatter(ct, os.path.join(args.fig_dir, "fig4_diff_vs_comments_scatter.png"))
    fig5_iterative_reviews(ct, os.path.join(args.fig_dir, "fig5_iterative_reviews.png"))
    fig6_merged_vs_abandoned(ct, os.path.join(args.fig_dir, "fig6_merged_vs_abandoned.png"))

    # Appendix
    write_appendix(families, all_tests, args.appendix)

    print(f"Wrote 6 figures and 14 CSV tables to {args.fig_dir}/")
    print(f"Wrote {args.appendix}")
    print(f"Holm check: {len(all_tests)} tests | "
          f"{sum(x['p'] < 0.05 for x in all_tests)} raw | "
          f"{sum(x['p_holm_table'] < 0.05 for x in all_tests)} table-Holm | "
          f"{sum(x['p_holm_global'] < 0.05 for x in all_tests)} global-Holm")


if __name__ == "__main__":
    main()
