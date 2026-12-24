"""
Lists, adds and closes the known coverage gaps in coverage_gaps.json.
The file is maintained by hand: this script does not detect gaps.

Usage:
    python scripts/coverage_gap_tracker.py [list | open | close GAP-ID | add FEATURE AREA PRIORITY NOTES | report]
"""
import argparse
import json
import subprocess
import sys

GAPS_FILE = "coverage_gaps.json"

def load_gaps():
    with open(GAPS_FILE, encoding="utf-8") as f:
        return json.load(f)

def save_gaps(data):
    with open(GAPS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def list_gaps(status_filter=None):
    data = load_gaps()
    gaps = data["gaps"]
    if status_filter:
        gaps = [g for g in gaps if g["status"] == status_filter]
    
    print(f"\n{'='*50}")
    print(f"COVERAGE GAPS ({len(gaps)} found)")
    print(f"{'='*50}")
    for gap in gaps:
        print(f"\n[{gap['id']}] {gap['feature']} — {gap['area']}")
        print(f"  Status  : {gap['status']}")
        print(f"  Priority: {gap['priority']}")
        print(f"  Notes   : {gap['notes']}")
    print()

def close_gap(gap_id: str):
    data = load_gaps()
    for gap in data["gaps"]:
        if gap["id"] == gap_id:
            gap["status"] = "closed"
            save_gaps(data)
            print(f"Closed gap: {gap_id}")
            return
    sys.exit(f"There is no gap with the ID {gap_id}")

def add_gap(feature: str, area: str, priority: str, notes: str):
    data = load_gaps()
    # highest number + 1: counting the gaps would repeat an ID once one has been deleted
    numbers = [int(g["id"].removeprefix("GAP-")) for g in data["gaps"]]
    new_gap = {
        "id": f"GAP-{max(numbers, default=0) + 1:03d}",
        "feature": feature,
        "area": area,
        "status": "open",
        "priority": priority,
        "notes": notes
    }
    data["gaps"].append(new_gap)
    save_gaps(data)
    print(f"Added: {new_gap['id']}")

def run_coverage_report():
    """Run pytest with coverage and print summary."""
    print("Running tests with coverage...\n")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/python/", "--cov=app", "--cov-report=term-missing", "-v"],
        capture_output=False
    )
    return result.returncode

def main(argv=None):
    parser = argparse.ArgumentParser(description="Track known coverage gaps.")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("list", help="show all gaps (default)")
    commands.add_parser("open", help="show open gaps")
    commands.add_parser("close", help="mark a gap as covered").add_argument("gap_id")
    add = commands.add_parser("add", help="add a new gap")
    add.add_argument("feature")
    add.add_argument("area")
    add.add_argument("priority", choices=["high", "medium", "low"])
    add.add_argument("notes")
    commands.add_parser("report", help="run the Python tests with coverage, then show open gaps")
    args = parser.parse_args(argv)

    if args.command == "close":
        close_gap(args.gap_id)
    elif args.command == "add":
        add_gap(args.feature, args.area, args.priority, args.notes)
    elif args.command == "report":
        code = run_coverage_report()
        list_gaps(status_filter="open")
        sys.exit(code)
    else:
        list_gaps(status_filter="open" if args.command == "open" else None)

if __name__ == "__main__":
    main()
