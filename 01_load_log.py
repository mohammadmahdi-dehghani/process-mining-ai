"""Step 1: load the event log, check its quality and save a clean copy.

Data: van Dongen, B. (2020). BPI Challenge 2020: Domestic Declarations.
4TU.ResearchData. https://doi.org/10.4121/uuid:3f422315-ed9d-4882-891f-e180b5b4feb5
Licence: CC BY-NC 4.0
"""

import hashlib
from pathlib import Path

import pm4py

DATASET_PAGE = "https://doi.org/10.4121/uuid:3f422315-ed9d-4882-891f-e180b5b4feb5"
MD5 = "6a78c39491498363ce4788e0e8ca75ef"  # published on the dataset page

DATA_DIR = Path("data")
RAW_FILE = DATA_DIR / "DomesticDeclarations.xes.gz"
CLEAN_FILE = DATA_DIR / "events_clean.csv"

# The three columns every process mining analysis needs
CASE = "case:concept:name"
ACTIVITY = "concept:name"
TIME = "time:timestamp"

# 2017 covers only two departments, 2018 the entire university
ANALYSIS_YEAR = 2018


def check_raw_file():
    """Stop with a clear message if the log is missing or damaged."""
    if not RAW_FILE.exists():
        raise SystemExit(f"Download {RAW_FILE.name} from {DATASET_PAGE} into {DATA_DIR}/")
    if hashlib.md5(RAW_FILE.read_bytes()).hexdigest() != MD5:
        raise SystemExit(f"{RAW_FILE} is damaged or a different version. Download it again.")


def check_quality(log):
    """Print the problems that would distort the analysis."""
    print("\n--- Data quality ---")
    print("Missing values: ", int(log[[CASE, ACTIVITY, TIME]].isna().sum().sum()))
    print("Duplicate events:", int(log.duplicated([CASE, ACTIVITY, TIME]).sum()))


def keep_analysis_year(log):
    """Keep complete cases that started in the analysis year.

    We filter by the start of the case, not by event date. Otherwise a case
    that started in December 2018 would lose its payment in January 2019.
    """
    start_year = log.groupby(CASE)[TIME].transform("min").dt.year

    print("\n--- Cases started per year ---")
    print(log.groupby(start_year)[CASE].nunique().rename_axis("year").to_string())
    print("Keeping only", ANALYSIS_YEAR)

    return log[start_year == ANALYSIS_YEAR]


def show_overview(log):
    """Print the basic facts about the log."""
    print("\n--- Overview ---")
    print("Cases:     ", log[CASE].nunique())
    print("Events:    ", len(log))
    print("Activities:", log[ACTIVITY].nunique())
    print("Period:    ", log[TIME].min().date(), "to", log[TIME].max().date())

    print("\n--- Events per activity ---")
    print(log[ACTIVITY].value_counts().to_string())


def main():
    check_raw_file()
    log = pm4py.read_xes(str(RAW_FILE))

    check_quality(log)
    log = log.dropna(subset=[CASE, ACTIVITY, TIME])
    log = log.drop_duplicates([CASE, ACTIVITY, TIME])
    # A stable sort keeps the original order of events with equal timestamps
    log = log.sort_values([CASE, TIME], kind="stable")
    log = keep_analysis_year(log)

    show_overview(log)
    log.to_csv(CLEAN_FILE, index=False)
    print(f"\nSaved clean log to {CLEAN_FILE}")


if __name__ == "__main__":
    main()
