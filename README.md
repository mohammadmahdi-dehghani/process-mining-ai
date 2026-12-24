# Process mining with an AI report

This project analyses how a university handled 8,260 travel expense declarations in 2018. Python and PM4Py calculate the results. Claude then turns the result tables into a short management report.

## Results

- **85.7%** of the cases follow the expected process exactly.
- **10.4%** of the submitted declarations were submitted more than once. Paid cases with this rework took a median of **13.2 days**, compared with 7.3 days without it.
- The two steps after final approval have the largest shares of waiting time: 28.5% and 23.5%.
- Almost all payments were made on a Thursday or a Monday.
- **7 paid cases** have no payment request. The data does not show why, so they need a manual check.

**My recommendation:** speed up the payment after final approval, for example with an extra payment run. This could help about 7,900 cases. Fewer rejections would help only about 900 cases, and some rejections are justified.

## Process map

The map shows every step between two activities that happened at least 50 times. It covers 99.9% of all steps and is easier to read than the full map. Red boxes are rejections.

```mermaid
flowchart TD
    start([Start])
    finish([End])
    a0["SUBMITTED by EMPLOYEE<br/>9,139"]
    a1["APPROVED by ADMINISTRATION<br/>8,184"]
    a2["FINAL_APPROVED by SUPERVISOR<br/>7,903"]
    a3["Payment Handled<br/>7,903"]
    a4["Request Payment<br/>7,896"]
    a5["APPROVED by BUDGET OWNER<br/>2,816"]
    a6["REJECTED by EMPLOYEE<br/>1,204"]:::rejected
    a7["REJECTED by ADMINISTRATION<br/>948"]:::rejected
    a8["REJECTED by SUPERVISOR<br/>222"]:::rejected
    a9["SAVED by EMPLOYEE<br/>100"]
    a10["REJECTED by BUDGET OWNER<br/>59"]:::rejected
    a0 -->|8,184| a1
    start -->|8,160| a0
    a3 -->|7,903| finish
    a2 -->|7,896| a4
    a4 -->|7,896| a3
    a1 -->|5,119| a2
    a1 -->|2,816| a5
    a5 -->|2,784| a2
    a6 -->|956| a0
    a0 -->|948| a7
    a7 -->|924| a6
    a6 -->|248| finish
    a8 -->|216| a6
    a1 -->|190| a8
    start -->|100| a9
    a9 -->|100| finish
    a1 -->|59| a10
    a10 -->|58| a6
    classDef rejected fill:#fde2e1,stroke:#c0392b,color:#000
```

## How it works

| Script | What it does | Result |
| --- | --- | --- |
| `01_load_log.py` | Checks the data and keeps the cases that started in 2018 | `data/events_clean.csv` |
| `02_process_map.py` | Discovers the process map | [process_map.md](output/process_map.md) |
| `03_kpis.py` | Calculates rework, throughput, rejections and waiting times | [kpis.md](output/kpis.md) |
| `04_conformance.py` | Compares the cases with the expected process and checks the payments | [conformance.md](output/conformance.md) |
| `05_ai_report.py` | Sends the result tables to Claude and saves the report | [ai_report.md](output/ai_report.md) |

## What I solved

**The first AI report was correct but not complete.** All its numbers were right, but it did not mention the 7 cases that were paid without a payment request. The reason was my input: this fact was not in the tables that the AI received. We added a payment check to `04_conformance.py`, and the second report found the 7 cases.

**The AI must not invent numbers.** My most important rule in the prompt is to use only numbers from the tables. Otherwise the AI could make up a number that is very different from the real one. The script also lists every number in the report that is not in the prompt.

## What I learned

- Rejections are not always bad. They can show that a control works.
- Rework costs time, so I measured it and did not filter it out.
- The 2017 data covers only two departments. I used only 2018 to keep the comparison fair.
- An AI report needs a human check, even if all its numbers are correct.

## Run it yourself

You need Python 3.9 or newer. These commands are for macOS and Linux.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Download `DomesticDeclarations.xes.gz` from the [dataset page](https://doi.org/10.4121/uuid:3f422315-ed9d-4882-891f-e180b5b4feb5) into a folder named `data`. Then run:

```bash
python 01_load_log.py
python 02_process_map.py
python 03_kpis.py
python 04_conformance.py
```

The AI report is optional and costs about 2 US cents. It sends only the result tables, never the event log. The preview is free and needs no account.

```bash
python 05_ai_report.py --preview
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python 05_ai_report.py
```

## Limits

- The results show what happened, not why. For example, cases with rework took longer, but this does not prove that rework caused the whole delay.
- The expected process is my model, based on the description on the dataset page.

## Data

van Dongen, B. (2020). *BPI Challenge 2020: Domestic Declarations*. 4TU.ResearchData. https://doi.org/10.4121/uuid:3f422315-ed9d-4882-891f-e180b5b4feb5

The data is published under CC BY-NC 4.0 and is not part of this repository.

## About

By [Mohammadmahdi Dehghani](https://www.linkedin.com/in/mohammadmahdi-dehghani/), student of Quality and Reliability Engineering (M.Eng.).

Built with Claude Code as pair programmer. Claude Code wrote most of the code. I chose the focus and the settings of the analysis, ran every step and reviewed the results.

## Licence

The code is published under the [GNU AGPL v3](LICENSE), the same licence as PM4Py. The dataset has its own licence, see [Data](#data).
