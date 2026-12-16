#!/usr/bin/env python3
"""Plot the distribution of review comments per merged OpenDev change.

Reads the data file written by download_comments.py and writes figures and
a summary table to figures/. See README.md for the comment definitions.
"""

import argparse
import gzip
import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


def parse_time(value):
    return datetime.strptime(value[:19], "%Y-%m-%d %H:%M:%S")


def load_table(path):
    """Return one row per change with the comment counts and change features."""
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    rows = []
    for r in data["changes"].values():
        row = {
            "number": r["number"],
            "project": r["project"],
            "owner_is_bot": r.get("owner_is_bot", False),
            "patch_sets": r["patch_sets"],
            "insertions": r["insertions"],
            "deletions": r["deletions"],
            "files_changed": r["files_changed"],
            "days_open": (parse_time(r["submitted"]) - parse_time(r["created"])
                          ).total_seconds() / 86400,
        }
        row.update(r["counts"])
        rows.append(row)
    df = pd.DataFrame(rows).sort_values("number").reset_index(drop=True)
    df["lines_changed"] = df["insertions"] + df["deletions"]
    df["comments_bot"] = df["comments"] - df["comments_human"]
    return df, data["metadata"]


def save(fig, out_dir, name):
    path = os.path.join(out_dir, name)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print("wrote", path)


def plot_histogram(df, out_dir):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    top = int(df["comments"].quantile(0.99))
    bins = np.arange(0, top + 2) - 0.5
    axes[0].hist(df["comments"].clip(upper=top), bins=bins, color="#4c72b0",
                 edgecolor="white", linewidth=0.3)
    axes[0].set_title(f"Comments per merged change (values above {top} shown at {top})")
    axes[0].set_xlabel("Comments per change")
    axes[0].set_ylabel("Number of changes")

    log_bins = np.logspace(0, np.log10(df["comments"].max() + 1), 40)
    axes[1].hist(df["comments"], bins=log_bins, color="#4c72b0",
                 edgecolor="white", linewidth=0.3, label="All comments")
    axes[1].hist(df["comments_excluding_ci"] + 0.0, bins=log_bins,
                 histtype="step", color="#c44e52", linewidth=1.5,
                 label="Without CI messages")
    axes[1].set_xscale("log")
    axes[1].set_yscale("log")
    axes[1].set_title("Same distribution on logarithmic axes")
    axes[1].set_xlabel("Comments per change (log scale)")
    axes[1].set_ylabel("Number of changes (log scale)")
    axes[1].legend()
    save(fig, out_dir, "01_distribution_comments_per_change.png")


def ccdf(values):
    x = np.sort(np.asarray(values))
    n = len(x)
    y = 1.0 - np.arange(n) / n  # share of changes with at least x comments
    return x, y


def plot_ccdf(df, out_dir):
    fig, ax = plt.subplots(figsize=(7, 4.8))
    for col, label, colour in [
        ("comments", "All comments (main count)", "#4c72b0"),
        ("comments_human", "Human authors only", "#55a868"),
        ("comments_excluding_ci", "Without CI messages", "#c44e52"),
    ]:
        x, y = ccdf(df[col])
        ax.step(np.maximum(x, 0.5), y, where="post", label=label, color=colour)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Comments per change, k (log scale)")
    ax.set_ylabel("Share of changes with at least k comments (log scale)")
    ax.set_title("Long tail of comment counts (complementary CDF)")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend()
    save(fig, out_dir, "02_ccdf_comments_per_change.png")


def plot_human_vs_bot(df, out_dir):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    parts = {
        "Inline\ncomments": (df["inline_comments_human"].sum(),
                             df["inline_comments_bot"].sum()),
        "Review\nmessages": (df["review_messages_human"].sum(),
                             df["review_messages"].sum()
                             - df["review_messages_human"].sum()),
        "CI\nmessages": (df["ci_messages_human"].sum(),
                         df["ci_messages"].sum() - df["ci_messages_human"].sum()),
    }
    labels = list(parts)
    humans = [parts[k][0] for k in labels]
    bots = [parts[k][1] for k in labels]
    axes[0].bar(labels, humans, color="#55a868", label="Human authors")
    axes[0].bar(labels, bots, bottom=humans, color="#8172b2", label="Bot or CI authors")
    for i, (h, b) in enumerate(zip(humans, bots)):
        axes[0].text(i, h + b, f"{h + b:,}", ha="center", va="bottom", fontsize=9)
    axes[0].set_ylabel("Number of comments")
    axes[0].set_title("Comments by type and author")
    axes[0].legend()

    bins = np.arange(0, int(df["comments"].quantile(0.99)) + 2) - 0.5
    axes[1].hist(df["comments_human"], bins=bins, histtype="stepfilled",
                 alpha=0.55, color="#55a868", label="Human authors")
    axes[1].hist(df["comments_bot"], bins=bins, histtype="step", linewidth=1.8,
                 color="#8172b2", label="Bot or CI authors")
    axes[1].set_xlabel("Comments per change")
    axes[1].set_ylabel("Number of changes")
    axes[1].set_title("Human and bot comments per change")
    axes[1].legend()
    save(fig, out_dir, "03_human_vs_bot.png")


def binned_median(ax, x, y, log_x):
    """Draw the median of y in bins of x."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if log_x:
        edges = np.unique(np.floor(np.logspace(0, np.log10(max(x.max(), 2) + 1), 15)))
    else:
        edges = np.unique(np.quantile(x, np.linspace(0, 1, 12)))
    centres, medians = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (x >= lo) & (x < hi) if hi != edges[-1] else (x >= lo) & (x <= hi)
        if mask.sum() >= 10:
            centres.append(np.sqrt(lo * max(hi, lo + 1e-9)) if log_x else (lo + hi) / 2)
            medians.append(np.median(y[mask]))
    ax.plot(centres, medians, color="#c44e52", marker="o", markersize=4,
            linewidth=1.5, label="Median in bin")


def plot_scatter(df, out_dir, col, xlabel, name, log_x):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    x = df[col].astype(float)
    x_plot = x + 1 if log_x else x  # shift so that zero is visible on a log axis
    for ax, ycol, title in [
        (axes[0], "comments", "All comments (main count)"),
        (axes[1], "comments_excluding_ci", "Without CI messages"),
    ]:
        ax.scatter(x_plot, df[ycol] + 1, s=8, alpha=0.25, color="#4c72b0",
                   edgecolors="none")
        binned_median(ax, x_plot, df[ycol] + 1, log_x)
        if log_x:
            ax.set_xscale("log")
        ax.set_yscale("log")
        rho = df[[col, ycol]].corr(method="spearman").iloc[0, 1]
        ax.set_title(f"{title} (Spearman rho = {rho:.2f})")
        ax.set_xlabel(xlabel + (" + 1, log scale" if log_x else ""))
        ax.legend(loc="upper left")
    axes[0].set_ylabel("Comments per change + 1 (log scale)")
    save(fig, out_dir, name)


def summary_table(df, out_dir):
    cols = ["comments", "comments_human", "comments_bot", "comments_excluding_ci",
            "comments_human_excluding_ci", "inline_comments", "review_messages",
            "ci_messages", "patch_sets", "lines_changed", "files_changed",
            "days_open"]
    rows = []
    for c in cols:
        s = df[c]
        rows.append({
            "variable": c,
            "total": round(float(s.sum()), 2) if c.startswith(("comments", "inline", "review", "ci")) else "",
            "mean": round(float(s.mean()), 2),
            "std": round(float(s.std()), 2),
            "min": round(float(s.min()), 2),
            "p25": round(float(s.quantile(0.25)), 2),
            "median": round(float(s.median()), 2),
            "p75": round(float(s.quantile(0.75)), 2),
            "p90": round(float(s.quantile(0.90)), 2),
            "p99": round(float(s.quantile(0.99)), 2),
            "max": round(float(s.max()), 2),
            "zero_changes": int((s == 0).sum()),
        })
    table = pd.DataFrame(rows)
    csv_path = os.path.join(out_dir, "summary_stats.csv")
    table.to_csv(csv_path, index=False)
    print("wrote", csv_path)

    features = ["patch_sets", "lines_changed", "files_changed", "days_open"]
    counts = ["comments", "comments_human", "comments_excluding_ci"]
    corr = df[features + counts].corr(method="spearman").loc[features, counts].round(3)
    corr_path = os.path.join(out_dir, "spearman_correlations.csv")
    corr.to_csv(corr_path, index_label="feature")
    print("wrote", corr_path)

    per_change = os.path.join(out_dir, "comments_per_change.csv")
    df.to_csv(per_change, index=False)
    print("wrote", per_change)
    return table, corr


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", default="data/comments_2026-11.json.gz")
    p.add_argument("--out-dir", default="figures")
    args = p.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    df, meta = load_table(args.input)
    print(f"{len(df)} merged changes from {args.input}")
    plot_histogram(df, args.out_dir)
    plot_ccdf(df, args.out_dir)
    plot_human_vs_bot(df, args.out_dir)
    plot_scatter(df, args.out_dir, "patch_sets", "Patch sets",
                 "04_comments_vs_patch_sets.png", log_x=False)
    plot_scatter(df, args.out_dir, "lines_changed", "Lines changed",
                 "05_comments_vs_lines_changed.png", log_x=True)
    plot_scatter(df, args.out_dir, "files_changed", "Files changed",
                 "06_comments_vs_files_changed.png", log_x=True)
    plot_scatter(df, args.out_dir, "days_open", "Days from creation to merge",
                 "07_comments_vs_days_open.png", log_x=True)
    table, corr = summary_table(df, args.out_dir)
    pd.set_option("display.width", 200)
    print(table.to_string(index=False))
    print(corr.to_string())


if __name__ == "__main__":
    main()
