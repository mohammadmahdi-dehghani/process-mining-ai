"""Step 2: discover the real process map (directly-follows graph) from the log.

Usage: python 02_process_map.py [minimum frequency]
Transitions that happen less often than the minimum are left out of the map.
"""

import sys
from pathlib import Path

import pandas as pd
import pm4py

CLEAN_FILE = Path("data/events_clean.csv")
OUTPUT_DIR = Path("output")

CASE = "case:concept:name"
ACTIVITY = "concept:name"
TIME = "time:timestamp"

DEFAULT_MINIMUM = 50

# Mermaid draws the map in the browser, GitHub shows it directly in Markdown
HTML_PAGE = """<!DOCTYPE html>
<meta charset="utf-8">
<title>Process map</title>
<style>body {{ background: white; }}</style>
<pre class="mermaid">
{diagram}
</pre>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({{ startOnLoad: true }});
</script>
"""


def load_log():
    if not CLEAN_FILE.exists():
        raise SystemExit("Run 01_load_log.py first")
    log = pd.read_csv(CLEAN_FILE)
    log[TIME] = pd.to_datetime(log[TIME], format="ISO8601", utc=True)
    return log


def to_mermaid(edges, log):
    """Translate the transitions into Mermaid text, rejections in red."""
    counts = log[ACTIVITY].value_counts()
    used = {name for edge in edges for name in edge}
    # Most frequent first, so the drawing starts with the main path
    ids = {name: f"a{i}" for i, name in enumerate(counts.index) if name in used}
    ids.update({"START": "start", "END": "finish"})

    lines = ["flowchart TD", "    start([Start])", "    finish([End])"]
    for name in counts.index:
        if name in used:
            style = ":::rejected" if "REJECTED" in name else ""
            label = name.replace("Declaration ", "")
            lines.append(f'    {ids[name]}["{label}<br/>{counts[name]:,}"]{style}')
    for (source, target), frequency in sorted(edges.items(), key=lambda e: -e[1]):
        lines.append(f"    {ids[source]} -->|{frequency:,}| {ids[target]}")
    lines.append("    classDef rejected fill:#fde2e1,stroke:#c0392b,color:#000")
    return "\n".join(lines)


def main():
    minimum = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_MINIMUM
    log = load_log()

    # The DFG counts how often one activity directly follows another
    dfg, starts, ends = pm4py.discover_dfg(
        log, activity_key=ACTIVITY, timestamp_key=TIME, case_id_key=CASE
    )
    edges = dict(dfg)
    edges.update({("START", name): n for name, n in starts.items()})
    edges.update({(name, "END"): n for name, n in ends.items()})
    shown = {edge: n for edge, n in edges.items() if n >= minimum}

    print(f"\nMinimum frequency: {minimum}")
    print(f"Transitions shown: {len(shown)} of {len(edges)}")
    print(f"Movements covered: {sum(shown.values()) / sum(edges.values()):.1%}")

    diagram = to_mermaid(shown, log)
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "process_map.md").write_text(f"```mermaid\n{diagram}\n```\n")
    (OUTPUT_DIR / "process_map.html").write_text(HTML_PAGE.format(diagram=diagram))
    print("Saved output/process_map.html and output/process_map.md")


if __name__ == "__main__":
    main()
