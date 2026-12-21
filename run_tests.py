"""Run every module's tests in its own process and print one count per module.

Exit code 0 only if every suite ran at least one test, none failed and none hung.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = ["rag-access-boundary", "agent-action-gate", "trace-sanitizer", "identity-policy-lab",
           "agent-security-gateway"]  # add new modules here
TIMEOUT = 120  # seconds per module; a hang counts as a failure


def run(module):
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", module, "-p", "test_*.py"],
            cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return 0, False, f"timed out after {TIMEOUT}s (a test hung)"
    out = proc.stderr + proc.stdout
    ran = re.search(r"Ran (\d+) test", out)
    return (int(ran.group(1)) if ran else 0), proc.returncode == 0, out


def main():
    all_ok = True
    for module in MODULES:
        count, ok, out = run(module)
        ok = ok and count > 0
        all_ok &= ok
        print(f"{module}: {count} tests, {'OK' if ok else 'FAIL'}")
        if not ok:
            print(out[-2000:])
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
