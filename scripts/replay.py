#!/usr/bin/env python3
"""Replay a JSONL trajectory log as a human-readable timeline.

Usage:
    python scripts/replay.py agent_logs/abc123.jsonl

Useful for post-hoc debugging: see exactly what the agent did, in what
order, and how long each step took.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# ANSI color helpers (degrade gracefully if not a tty)
def _color(s: str, code: str) -> str:
    if not sys.stdout.isatty():
        return s
    return f"\033[{code}m{s}\033[0m"


def red(s: str) -> str: return _color(s, "31")
def green(s: str) -> str: return _color(s, "32")
def yellow(s: str) -> str: return _color(s, "33")
def blue(s: str) -> str: return _color(s, "34")
def cyan(s: str) -> str: return _color(s, "36")
def dim(s: str) -> str: return _color(s, "2")


def render_event(event: dict) -> None:
    t = event.get("t", 0)
    etype = event.get("event", "?")
    timestamp = f"[{t:7.2f}s]"

    if etype == "session_start":
        print(f"{timestamp} {green('START')}  task: {event.get('task', '')[:80]}")
    elif etype == "iter_start":
        print(f"{timestamp} {dim('iter')}   #{event.get('iteration')}")
    elif etype == "model_response":
        sr = event.get("stop_reason", "?")
        ins = event.get("input_tokens", 0)
        outs = event.get("output_tokens", 0)
        print(
            f"{timestamp} {blue('MODEL')}  stop={sr}  "
            f"in={ins} out={outs}"
        )
    elif etype == "tool_call":
        marker = red("✗") if event.get("is_error") else green("✓")
        tool = event.get("tool", "?")
        inp = json.dumps(event.get("input", {}), ensure_ascii=False)[:80]
        preview = (event.get("preview") or "")[:100].replace("\n", " ")
        print(f"{timestamp} {cyan('TOOL')}   {marker} {tool}({inp})")
        if preview:
            print(f"{' ' * len(timestamp)}        {dim(preview)}")
    elif etype == "rate_limit":
        print(f"{timestamp} {yellow('RATE')}   attempt {event.get('attempt')}")
    elif etype == "api_error":
        print(f"{timestamp} {red('ERROR')}  {event.get('error', '')}")
    elif etype == "completed":
        print(
            f"{timestamp} {green('DONE')}   "
            f"iterations={event.get('iterations')}"
        )
    elif etype == "max_iterations":
        print(f"{timestamp} {red('LIMIT')}  hit iteration cap")
    elif etype == "budget_exceeded":
        print(f"{timestamp} {red('BUDGET')} {event.get('used')} tokens used")
    else:
        print(f"{timestamp} {dim(etype)}   {event}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="JSONL trajectory file")
    args = parser.parse_args()

    if not args.path.exists():
        print(f"No such file: {args.path}", file=sys.stderr)
        return 1

    summary = {"total_input": 0, "total_output": 0, "tool_calls": 0, "errors": 0}

    for line in args.path.read_text().splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            print(dim(f"[skip malformed line: {line[:60]}]"))
            continue
        render_event(event)

        if event.get("event") == "model_response":
            summary["total_input"] += event.get("input_tokens", 0)
            summary["total_output"] += event.get("output_tokens", 0)
        elif event.get("event") == "tool_call":
            summary["tool_calls"] += 1
            if event.get("is_error"):
                summary["errors"] += 1

    print()
    print(dim("─" * 60))
    print(
        f"Summary: {summary['total_input']:,} input tokens, "
        f"{summary['total_output']:,} output tokens, "
        f"{summary['tool_calls']} tool calls "
        f"({summary['errors']} errored)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
