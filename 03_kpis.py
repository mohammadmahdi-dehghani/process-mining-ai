"""Step 3: measure throughput time, rework, rejection rates and waiting times."""

from pathlib import Path

import pandas as pd

CLEAN_FILE = Path("data/events_clean.csv")
REPORT_FILE = Path("output/kpis.md")

CASE = "case:concept:name"
ACTIVITY = "concept:name"
TIME = "time:timestamp"

SUBMITTED = "SUBMITTED by EMPLOYEE"
PAID = "Payment Handled"
# Each department with the activity that means "approved"
DEPARTMENTS = {
    "ADMINISTRATION": "APPROVED by ADMINISTRATION",
    "BUDGET OWNER": "APPROVED by BUDGET OWNER",
    "SUPERVISOR": "FINAL_APPROVED by SUPERVISOR",
}
MINIMUM = 50  # same limit as the process map


def load_log():
    if not CLEAN_FILE.exists():
        raise SystemExit("Run 01_load_log.py first")
    log = pd.read_csv(CLEAN_FILE)
    log[TIME] = pd.to_datetime(log[TIME], format="ISO8601", utc=True)
    log[ACTIVITY] = log[ACTIVITY].str.replace("Declaration ", "")
    return log


def in_days(duration):
    return duration.dt.total_seconds() / 86400


def build_cases(log):
    """One row per case: duration, number of submissions, paid or not."""
    times = log.groupby(CASE)[TIME]
    return pd.DataFrame({
        "days": in_days(times.max() - times.min()),
        "submissions": (log[ACTIVITY] == SUBMITTED).groupby(log[CASE]).sum(),
        "paid": (log[ACTIVITY] == PAID).groupby(log[CASE]).any(),
    })


def throughput(cases):
    """Compare paid cases only: unpaid cases never reached the end."""
    paid = cases[cases["paid"]]
    group = (paid["submissions"] > 1).map({False: "Without rework", True: "With rework"})
    table = paid.groupby(group)["days"].agg(["count", "median", "mean"])
    table.loc["All paid cases"] = paid["days"].agg(["count", "median", "mean"])
    table["count"] = table["count"].astype(int)
    return table.rename_axis("Group").round(1)


def rejection_rates(log):
    """Rejections divided by all decisions of the same department."""
    counts = log[ACTIVITY].value_counts()
    rows = []
    for department, approved in DEPARTMENTS.items():
        rejections = counts[f"REJECTED by {department}"]
        decisions = rejections + counts[approved]
        rows.append([department, rejections, decisions, round(100 * rejections / decisions, 1)])
    return pd.DataFrame(rows, columns=["Department", "Rejections", "Decisions", "Rate %"])


def waiting_times(log):
    """Days between one activity and the next one in the same case."""
    cases = log.groupby(CASE)
    steps = pd.DataFrame({
        "step": log[ACTIVITY] + " -> " + cases[ACTIVITY].shift(-1),
        "days": in_days(cases[TIME].shift(-1) - log[TIME]),
    }).dropna()
    table = steps.groupby("step")["days"].agg(["count", "median", "mean", "sum"])
    table["share %"] = 100 * table["sum"] / table["sum"].sum()
    table = table[table["count"] >= MINIMUM].sort_values("sum", ascending=False)
    return table.drop(columns="sum").rename_axis("Step").round(1)


def payment_days(log):
    """Count payments and payment runs (payments with the same timestamp) per weekday."""
    paid_at = log.loc[log[ACTIVITY] == PAID, TIME]
    table = paid_at.groupby(paid_at.dt.day_name()).agg(["count", "nunique"])
    table.columns = ["Payments", "Payment runs"]
    return table.sort_values("Payments", ascending=False).rename_axis("Weekday")


def to_markdown(table):
    """Write a table as Markdown so GitHub can show it."""
    rows = [table.columns, ["---"] * len(table.columns), *table.values.tolist()]
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in rows)


def main():
    log = load_log()
    cases = build_cases(log)
    submitted = cases[cases["submissions"] > 0]
    reworked = int((submitted["submissions"] > 1).sum())
    rework_line = (
        f"{reworked:,} of {len(submitted):,} submitted declarations "
        f"({reworked / len(submitted):.1%}) were submitted more than once."
    )

    report = ["# KPIs 2018", "## Rework", rework_line]
    for title, table in {
        "Throughput time in days (paid cases)": throughput(cases).reset_index(),
        "Rejection rate per department": rejection_rates(log),
        "Waiting time per step in days": waiting_times(log).reset_index(),
        "Payments per weekday": payment_days(log).reset_index(),
    }.items():
        print(f"\n--- {title} ---")
        print(table.to_string(index=False))
        report += [f"## {title}", to_markdown(table)]

    print(f"\nRework: {rework_line}")
    REPORT_FILE.parent.mkdir(exist_ok=True)
    REPORT_FILE.write_text("\n\n".join(report) + "\n")
    print(f"Saved {REPORT_FILE}")


if __name__ == "__main__":
    main()
