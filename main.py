#!/usr/bin/env python3
"""
Eko Claws — Main entry point

Usage:
    python main.py <claw_name>                  # run with example input
    python main.py <claw_name> <input.json>     # run with custom input
    python main.py --list                        # list available claws

Claw names: research | support | metro | evaluation
"""

import json
import sys
from pathlib import Path


def print_usage():
    print(__doc__)


def list_claws():
    from claws import CLAW_REGISTRY

    print("\nAvailable Claws:\n")
    for name, cls in CLAW_REGISTRY.items():
        print(f"  {name:14s}  {cls.description}")
    print()


def run_claw(claw_name: str, input_path: str | None = None):
    from claws import CLAW_REGISTRY

    if claw_name not in CLAW_REGISTRY:
        print(f"Unknown claw: '{claw_name}'")
        print(f"Available: {', '.join(CLAW_REGISTRY.keys())}")
        sys.exit(1)

    # Load input
    if input_path:
        path = Path(input_path)
    else:
        path = Path("examples") / f"{claw_name}_input.json"

    if not path.exists():
        print(f"Input file not found: {path}")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as fh:
        input_data = json.load(fh)

    print(f"\n{'='*60}")
    print(f"  Running: {claw_name} claw")
    print(f"  Input:   {path}")
    print(f"{'='*60}\n")

    # Instantiate and execute
    claw_cls = CLAW_REGISTRY[claw_name]
    claw = claw_cls()
    output = claw.execute(input_data)

    # Print summary
    print(f"\n{'='*60}")
    print(f"  Result Summary")
    print(f"{'='*60}")
    print(f"  Status:      {output.workflow_state.value}")
    print(f"  Escalation:  {output.escalation.value}")
    print(f"  Duration:    {output.duration_seconds:.2f}s")
    print(f"  Output dir:  outputs/{claw_name}/")
    print(f"{'='*60}\n")

    # Print the final result as formatted JSON
    print(json.dumps(output.result, indent=2, default=str))
    print()


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("--help", "-h"):
        print_usage()
        sys.exit(0)

    if args[0] == "--list":
        list_claws()
        sys.exit(0)

    claw_name = args[0]
    input_path = args[1] if len(args) > 1 else None
    run_claw(claw_name, input_path)


if __name__ == "__main__":
    main()
