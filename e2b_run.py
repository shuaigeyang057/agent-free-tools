#!/usr/bin/env python3
"""Run one command in a fresh E2B sandbox, then kill the sandbox.

Needs the official e2b Python SDK and E2B_API_KEY in the environment:
  pip install e2b
  E2B_API_KEY=... python3 e2b_run.py -- echo hello
"""

import argparse
import json
import os
import sys

from e2b import Sandbox


def main():
    parser = argparse.ArgumentParser(description="Run a command in an E2B sandbox")
    parser.add_argument("--template", default="base")
    parser.add_argument("--timeout", type=int, default=120,
                        help="Sandbox lifetime in seconds")
    parser.add_argument("--command-timeout", type=int, default=60)
    parser.add_argument("command", nargs=argparse.REMAINDER,
                        help="Command to run, after --")
    args = parser.parse_args()

    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("give a command after --")
    if not os.environ.get("E2B_API_KEY"):
        raise SystemExit("set E2B_API_KEY first")

    sandbox = Sandbox.create(template=args.template, timeout=args.timeout,
                             request_timeout=180)
    try:
        result = sandbox.commands.run(" ".join(command),
                                      timeout=args.command_timeout)
        print(json.dumps({
            "sandbox_id": sandbox.sandbox_id,
            "exit_code": result.exit_code,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }, ensure_ascii=False, indent=2))
    finally:
        killed = sandbox.kill()
        print(json.dumps({"killed": killed}), file=sys.stderr)


if __name__ == "__main__":
    main()
