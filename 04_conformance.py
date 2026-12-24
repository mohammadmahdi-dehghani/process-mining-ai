"""Step 4: compare the real cases with the to-be process.

The to-be process follows the description on the dataset page. The budget
owner is optional: if budget owner and supervisor are the same person,
only one of the two approvals is needed.
"""

from collections import Counter
from pathlib import Path

import pandas as pd
import pm4py

CLEAN_FILE = Path("data/events_clean.csv")
REPORT_FILE = Path("output/conformance.md")

CASE = "case:concept:name"
ACTIVITY = "concept:name"
TIME = "time:timestamp"

# "->" means in this order, "X" means one of these, "tau" means do nothing
TO_BE_MODEL = """->(
    'SUBMITTED by EMPLOYEE',
    'APPROVED by ADMINISTRATION',
    X('APPROVED by BUDGET OWNER', tau),
    'FINAL_APPROVED by SUPERVISOR',
    'Request Payment',
    'Payment Handled'
)"""

# Every paid case should contain these steps
PAYMENT_CONTROLS = [
    "APPROVED by ADMINISTRATION",
    "FINAL_APPROVED by SUPERVISOR",
    "Request Payment",
]

SKIP = ">>"  # PM4Py's sign for "nothing happened on this side"


def load_log():
    if not CLEAN_FILE.exists():
        raise SystemExit("Run 01_load_log.py first")
    log = pd.read_csv(CLEAN_FILE)
    log[TIME] = pd.to_datetime(log[TIME], format="ISO8601", utc=True)
    log[ACTIVITY] = log[ACTIVITY].str.replace("Declaration ", "")
    return log


def find_deviations(alignment):
    """List the differences between one case and the model."""
    deviations = set()
    for in_log, in_model in alignment:
        if in_model == SKIP:
            deviations.add(f"Extra: {in_log}")
        elif in_log == SKIP and in_model is not None:
            deviations.add(f"Missing: {in_model}")
    return deviations


def check_payments(log):
    """Count the paid cases in which a control step never happened."""
    steps = log.groupby(CASE)[ACTIVITY].agg(set)
    paid = steps[steps.map(lambda done: "Payment Handled" in done)]
    rows = [
        f"| {control} | {sum(control not in done for done in paid):,} |"
        for control in PAYMENT_CONTROLS
    ]
    return "\n".join([
        "## Payment controls",
        "",
        f"{len(paid):,} cases were paid. This table counts the paid cases without a control step.",
        "",
        "| Step that never happened | Paid cases |",
        "| --- | --- |",
        *rows,
    ])


def main():
    log = load_log()
    tree = pm4py.parse_process_tree(" ".join(TO_BE_MODEL.split()))
    net, start, end = pm4py.convert_to_petri_net(tree)

    # An alignment is the cheapest way to match a case with the model
    results = pm4py.conformance_diagnostics_alignments(
        log, net, start, end,
        activity_key=ACTIVITY, timestamp_key=TIME, case_id_key=CASE,
    )
    per_case = [find_deviations(result["alignment"]) for result in results]

    total = len(per_case)
    conforming = sum(not deviations for deviations in per_case)
    summary = f"{conforming:,} of {total:,} cases ({conforming / total:.1%}) follow the to-be process exactly."

    # Each deviation counts once per case
    counts = Counter(d for deviations in per_case for d in deviations)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    rows = [f"| {name} | {n:,} | {n / total:.1%} |" for name, n in ranked]
    table = "\n".join(["| Deviation | Cases | Share of all cases |", "| --- | --- | --- |", *rows])

    controls = check_payments(log)

    print(f"\n{summary}\n\n{table}\n\n{controls}")
    REPORT_FILE.parent.mkdir(exist_ok=True)
    REPORT_FILE.write_text(f"# Conformance 2018\n\n{summary}\n\n{table}\n\n{controls}\n")
    print(f"\nSaved {REPORT_FILE}")


if __name__ == "__main__":
    main()
