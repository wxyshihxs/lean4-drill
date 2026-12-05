"""CLI entry point for lean4-drill."""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__
from .data import DRILLS, TACTICS, UNICODE_SHORTCUTS


def convert_unicode(text: str) -> str:
    """Replace Lean 4 backslash shortcuts with Unicode symbols."""
    result = text
    # Longest shortcuts first to avoid partial prefix replacement (e.g., \notin vs \not)
    for abbr, sym, _ in sorted(UNICODE_SHORTCUTS, key=lambda x: len(x[0]), reverse=True):
        result = result.replace(abbr, sym)
    return result


def audit_lean_source(source: str, filename: str = "<stdin>") -> dict:
    """Scan a Lean 4 source file for sorry, admit, custom axioms, and unsafe blocks."""
    # Strip line comments (-- ...) and simple block comments (/- ... -/)
    no_block = re.sub(r"/-.*?-/", "", source, flags=re.S)
    findings = []
    patterns = [
        ("sorry", re.compile(r"\bsorry\b"), "Proof contains incomplete placeholder `sorry`."),
        ("admit", re.compile(r"\badmit\b"), "Proof contains `admit` (unproved goal)."),
        ("custom_axiom", re.compile(r"^\s*(?:private\s+|protected\s+)?axiom\b"), "Declares a custom `axiom` (adds to trust base)."),
        ("unsafe", re.compile(r"\bunsafe\b"), "Uses `unsafe` declaration/block."),
        ("implemented_by", re.compile(r"@\[.*implemented_by.*\]"), "Uses `@[implemented_by]` kernel/runtime override."),
    ]
    for lineno, raw_line in enumerate(no_block.splitlines(), 1):
        code_line = raw_line.split("--", 1)[0]
        if not code_line.strip():
            continue
        for kind, pat, message in patterns:
            if pat.search(code_line):
                findings.append({
                    "line": lineno,
                    "kind": kind,
                    "message": message,
                    "snippet": code_line.strip()[:100],
                })
    return {
        "file": filename,
        "lines": len(source.splitlines()),
        "clean_static_scan": len(findings) == 0,
        "findings": findings,
        "note": "Static scan catches obvious sorry/admit/axiom/unsafe tokens. Always verify with Lean's kernel (`lean` / `#print axioms`) for full soundness.",
    }


def normalize_tactic(raw: str) -> str:
    return " ".join(raw.strip().split())


def check_step_answer(step: dict, answer: str) -> tuple[bool, bool]:
    """Return (is_correct, finishes_drill_immediately)."""
    norm = normalize_tactic(convert_unicode(answer))
    one_shots = {normalize_tactic(x) for x in step.get("one_shot", [])}
    accepted = {normalize_tactic(x) for x in step["accepted"]}
    if norm in one_shots:
        return True, True
    return norm in accepted, False


def cmd_unicode(args) -> int:
    q = (args.filter or "").lower().strip()
    rows = [
        (abbr, sym, desc)
        for abbr, sym, desc in UNICODE_SHORTCUTS
        if not q or q in abbr.lower() or q in sym.lower() or q in desc.lower()
    ]
    if args.json:
        print(json.dumps([{"shortcut": a, "symbol": s, "description": d} for a, s, d in rows], ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print(f"No Unicode shortcut matching '{args.filter}'.")
        return 1
    print(f"{'Shortcut':<12} {'Symbol':<8} Description")
    print("-" * 56)
    for abbr, sym, desc in rows:
        print(f"{abbr:<12} {sym:<8} {desc}")
    return 0


def cmd_convert(args) -> int:
    text = " ".join(args.text) if args.text else sys.stdin.read()
    print(convert_unicode(text))
    return 0


def cmd_tactic(args) -> int:
    if not args.name:
        if args.json:
            print(json.dumps(TACTICS, ensure_ascii=False, indent=2))
            return 0
        print("Core Lean 4 Tactics (run `lean4-drill tactic <name>` for details):\n")
        for name, info in TACTICS.items():
            print(f"  {name:<12} {info['summary']}")
        return 0
    key = args.name.lower().strip()
    if key not in TACTICS:
        print(f"Unknown tactic '{args.name}'. Available: {', '.join(TACTICS.keys())}")
        return 1
    info = TACTICS[key]
    if args.json:
        print(json.dumps({"tactic": key, **info}, ensure_ascii=False, indent=2))
        return 0
    print(f"\n=== {key} ===")
    print(info["summary"])
    print("\nBefore:")
    for line in info["before"].splitlines():
        print(f"  {line}")
    print("\nAfter:")
    for line in info["after"].splitlines():
        print(f"  {line}")
    print("\nExample:")
    for line in info["example"].splitlines():
        print(f"  {line}")
    print("\nTry in browser (no install): https://leanproofs.com/playground\n")
    return 0


def cmd_audit(args) -> int:
    path = Path(args.file)
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2
    source = path.read_text(encoding="utf-8")
    report = audit_lean_source(source, str(path))
    if args.compile:
        lean_bin = shutil.which("lean")
        if not lean_bin:
            report["local_lean"] = {"ran": False, "reason": "lean not found in PATH"}
        else:
            proc = subprocess.run([lean_bin, str(path)], capture_output=True, text=True)
            report["local_lean"] = {
                "ran": True,
                "exit_code": proc.returncode,
                "output": (proc.stdout + proc.stderr).strip()[:2000],
            }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["clean_static_scan"] else 1
    print(f"\nAudit report for {report['file']} ({report['lines']} lines)")
    print("-" * 56)
    if report["clean_static_scan"]:
        print("Static scan: CLEAN (no sorry, admit, custom axiom, or unsafe detected).")
    else:
        print(f"Static scan: {len(report['findings'])} finding(s):")
        for f in report["findings"]:
            print(f"  Line {f['line']} [{f['kind']}]: {f['message']}")
            print(f"    > {f['snippet']}")
    if "local_lean" in report:
        ll = report["local_lean"]
        if not ll["ran"]:
            print(f"Local Lean check: skipped ({ll['reason']}).")
        else:
            status = "PASSED (exit 0)" if ll["exit_code"] == 0 else f"FAILED (exit {ll['exit_code']})"
            print(f"Local Lean check: {status}")
            if ll["output"]:
                print(ll["output"])
    print(f"\nNote: {report['note']}\n")
    return 0 if report["clean_static_scan"] else 1


def cmd_play(args) -> int:
    drills = DRILLS
    if args.drill:
        drills = [d for d in DRILLS if d["id"] == args.drill]
        if not drills:
            print(f"Unknown drill '{args.drill}'. Available: {', '.join(d['id'] for d in DRILLS)}")
            return 1

    print("\n=== lean4-drill: Interactive Lean 4 Tactic Trainer ===")
    print("Type the next Lean 4 tactic to transform the goal. Commands: `hint`, `skip`, `quit`.\n")
    solved = 0
    streak = 0
    for idx, drill in enumerate(drills, 1):
        print(f"[{idx}/{len(drills)}] {drill['title']}")
        print(f"  {drill['statement']}\n")
        completed = True
        for step_idx, step in enumerate(drill["steps"], 1):
            print(f"Current goal (step {step_idx}/{len(drill['steps'])}):")
            for line in step["goal"].splitlines():
                print(f"  {line}")
            while True:
                try:
                    raw = input("tactic> ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nSession ended.")
                    return 0
                if not raw:
                    continue
                if raw.lower() in ("quit", "exit", "q"):
                    print(f"\nScore: {solved}/{len(drills)} solved. Keep practicing at https://leanproofs.com/learn")
                    return 0
                if raw.lower() == "hint":
                    print(f"  Hint: {step['hint']}")
                    continue
                if raw.lower() == "skip":
                    print(f"  Skipped. Example answer: `{step['accepted'][0]}`\n")
                    completed = False
                    streak = 0
                    break
                ok, one_shot = check_step_answer(step, raw)
                if ok:
                    print("  ✓ Nice move!\n")
                    if one_shot:
                        print("  ★ One-shot proof!\n")
                    break
                print("  ✗ Not quite. Type `hint` for a clue or `skip` to see an answer.")
            if not completed:
                break
            if ok and one_shot:
                break
        if completed:
            solved += 1
            streak += 1
            print(f"Goals accomplished! (Streak: {streak})")
            print(f"Try editing this live in browser: {drill['playground_url']}\n")
    print(f"Session complete: {solved}/{len(drills)} drills solved!")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="lean4-drill",
        description="Interactive Lean 4 tactic trainer, Unicode converter, cheat-sheet, and sorry/axiom auditor.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    sp_play = sub.add_parser("play", help="Play the interactive Lean 4 tactic goal-state trainer")
    sp_play.add_argument("--drill", help="Run a specific drill ID (e.g., equality-rewrite, and-comm)")
    sp_play.set_defaults(func=cmd_play)

    sp_tac = sub.add_parser("tactic", help="Show a core Lean 4 tactic cheat-sheet")
    sp_tac.add_argument("name", nargs="?", help="Tactic name (omit to list all)")
    sp_tac.add_argument("--json", action="store_true", help="Output JSON")
    sp_tac.set_defaults(func=cmd_tactic)

    sp_uni = sub.add_parser("unicode", help="List or search Lean 4 Unicode input shortcuts")
    sp_uni.add_argument("filter", nargs="?", help="Optional filter substring")
    sp_uni.add_argument("--json", action="store_true", help="Output JSON")
    sp_uni.set_defaults(func=cmd_unicode)

    sp_conv = sub.add_parser("convert", help="Convert Lean backslash escapes (\\forall, \\to, ...) into Unicode")
    sp_conv.add_argument("text", nargs="*", help="Text to convert (or pipe via stdin)")
    sp_conv.set_defaults(func=cmd_convert)

    sp_aud = sub.add_parser("audit", help="Scan a .lean file for sorry, admit, custom axioms, and unsafe blocks")
    sp_aud.add_argument("file", help="Path to .lean file")
    sp_aud.add_argument("--compile", action="store_true", help="Also run local `lean` compiler if installed")
    sp_aud.add_argument("--json", action="store_true", help="Output JSON")
    sp_aud.set_defaults(func=cmd_audit)

    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
