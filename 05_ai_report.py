"""Step 5: let Claude write a short management report from the result tables.

Usage: python 05_ai_report.py --preview   show what would be sent (free)
       python 05_ai_report.py             send it and save the report (paid)

Only the summary tables are sent, never the event log. The credentials come
from the environment, never from this file.
"""

import re
import sys
from pathlib import Path

import anthropic

TABLES = [Path("output/kpis.md"), Path("output/conformance.md")]
REPORT_FILE = Path("output/ai_report.md")

MODEL = "claude-opus-5-6"
# US dollars per million tokens, December 2026
INPUT_PRICE, OUTPUT_PRICE = 4, 20

INSTRUCTIONS = """You write a short report for the manager of a travel expense process.
The tables below were calculated from the 2018 event log of a university.

Rules:
- Use only numbers that appear in the tables. Do not calculate new ones.
- Rejections show that a control works. Do not call them violations.
- The data shows what happened, not why. Mark every possible cause as a hypothesis.
- Write at most 250 words in simple English, in Markdown, with these sections:
  Key findings, Recommendation, Open questions.
"""


def build_prompt():
    for table in TABLES:
        if not table.exists():
            raise SystemExit(f"{table} is missing. Run the scripts 03 and 04 first")
    return INSTRUCTIONS + "\n" + "\n".join(table.read_text() for table in TABLES)


def ask_claude(prompt):
    client = anthropic.Anthropic()
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "medium"},
            messages=[{"role": "user", "content": prompt}],
        )
    except TypeError as error:  # raised by the SDK when it finds no credentials
        raise SystemExit(f"Sign in first: {error}")
    except anthropic.AuthenticationError:
        raise SystemExit("Claude did not accept the sign-in. Sign in again")
    except anthropic.APIStatusError as error:
        raise SystemExit(f"Claude returned an error: {error.message}")
    except anthropic.APIConnectionError:
        raise SystemExit("No connection to Claude. Check your internet connection")
    if response.stop_reason != "end_turn":
        raise SystemExit(f"The report is not complete: {response.stop_reason}")
    return response


def find_numbers(text):
    return {n.replace(",", "") for n in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", text)}


def main():
    prompt = build_prompt()
    if "--preview" in sys.argv:
        print(prompt)
        return

    response = ask_claude(prompt)
    report = "".join(block.text for block in response.content if block.type == "text")
    REPORT_FILE.write_text(report.strip() + "\n")
    print(report)

    # A first automatic check. It cannot tell if a number is used correctly.
    unknown = find_numbers(report) - find_numbers(prompt)
    print("\nNumbers not found in the tables:", ", ".join(sorted(unknown)) or "none")

    usage = response.usage
    cost = (usage.input_tokens * INPUT_PRICE + usage.output_tokens * OUTPUT_PRICE) / 1e6
    print(f"Cost: about ${cost:.3f}")
    print(f"Saved {REPORT_FILE}. Check it against the tables before you use it")


if __name__ == "__main__":
    main()
