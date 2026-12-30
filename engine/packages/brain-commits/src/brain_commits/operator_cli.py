"""`python -m brain_commits.operator_cli <command>`: the verified operator boundary.

    python -m brain_commits.operator_cli activate-policy \\
        --request-file request.json --token-file token.txt

The request file is one `operator-command/v1` document whose `operation` equals the
command. The bearer token is read from a file and never printed or logged. There is no
web route to these commands. Exit codes: 0 recorded or replayed, 1 refused, 2 invalid
invocation. Output is one JSON document: record IDs and a status, or a stable code.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any
from uuid import uuid4

from brain_domain.commits import OperatorRefused

from brain_commits.commands import COMMANDS

MAX_REQUEST_BYTES = 1_048_576
_TRACE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")


def _emit(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, sort_keys=True) + "\n")


def _compose() -> Any:
    # Lazy: the package itself depends on ports only.
    from brain_persistence.operator_runtime import compose

    return compose


COMPOSE: Callable[[], Any] = _compose


def _trace_id(raw: str) -> str:
    if not _TRACE_ID.fullmatch(raw):
        raise argparse.ArgumentTypeError("a trace ID has at most 128 letters, digits or ._:-")
    return raw


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brain_commits.operator_cli",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        command = sub.add_parser(name)
        command.add_argument("--request-file", type=Path, required=True)
        command.add_argument("--token-file", type=Path, required=True)
        command.add_argument(
            "--trace-id", type=_trace_id, default=None, help="correlates the audit record"
        )
    return parser


def _request(path: Path, command: str) -> dict[str, Any]:
    try:
        if path.stat().st_size > MAX_REQUEST_BYTES:
            raise OperatorRefused("invalid_request")
        request = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise OperatorRefused("invalid_request") from None
    if not isinstance(request, dict) or request.get("operation") != command:
        raise OperatorRefused("invalid_request")
    return request


async def run_command(args: argparse.Namespace, emit: Callable[[dict[str, Any]], None]) -> int:
    trace_id = args.trace_id or str(uuid4())
    base = {"operation": args.command, "trace_id": trace_id}
    try:
        request = _request(args.request_file, args.command)
        async with COMPOSE()(args.token_file) as (runner, principal):
            receipt = await runner.run(principal, request, trace_id=trace_id)
    except OperatorRefused as refused:
        emit({**base, "status": "REFUSED", "code": refused.code})
        return 1
    emit(
        {
            **base,
            "record_id": str(receipt.record_id),
            "event_id": str(receipt.event_id),
            "status": receipt.status,
        }
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code not in (0, None) else 0
    return asyncio.run(run_command(args, _emit))


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
