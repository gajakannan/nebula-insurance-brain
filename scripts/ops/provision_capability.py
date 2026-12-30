#!/usr/bin/env python3
"""Offline provisioning of operator capabilities and issuer bindings (F0018).

OS access plus the dedicated `brain_provisioner` credential is the trusted control.
There is no web endpoint, implied role or automatic renewal. The credential is read
from BRAIN_PROVISIONER_DATABASE_URL only; it is never part of the API, worker or
operator CLI configuration.

    python scripts/ops/provision_capability.py grant --principal <uuid> --tenant <uuid> \\
        --knowledge-base <uuid> --action release_source_policy --expires-at <iso> \\
        --operator <name> --approval-ref <ref> [--target <uuid>]
    python scripts/ops/provision_capability.py revoke --capability <uuid> \\
        --operator <name> --approval-ref <ref>
    python scripts/ops/provision_capability.py bind-issuer --login brain_worker_issuer \\
        --principal <uuid> --operator <name> --approval-ref <ref>
    python scripts/ops/provision_capability.py list --tenant <uuid> --knowledge-base <uuid>
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from brain_domain.commits import OperatorAction
from brain_persistence.operator_capabilities import (
    bind_issuer,
    grant_capability,
    list_capabilities,
    revoke_capability,
    unbind_issuer,
)
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.orm import Session

CREDENTIAL = "BRAIN_PROVISIONER_DATABASE_URL"
_CODE = re.compile(r"\b(?:capability|issuer)_[a-z_]+\b")
ISSUER_LOGINS = ("brain_worker_issuer", "brain_ontology_issuer")


def _aware(raw: str) -> datetime:
    value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("an expiry needs an explicit offset")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    grant = sub.add_parser("grant")
    grant.add_argument("--principal", type=UUID, required=True)
    grant.add_argument("--action", choices=[a.value for a in OperatorAction], required=True)
    grant.add_argument("--target", type=UUID)
    grant.add_argument("--expires-at", type=_aware, required=True)
    revoke = sub.add_parser("revoke")
    revoke.add_argument("--capability", type=UUID, required=True)
    listing = sub.add_parser("list")
    bind = sub.add_parser("bind-issuer", help="let a login act for one service principal")
    unbind = sub.add_parser("unbind-issuer")
    for command in (bind, unbind):
        command.add_argument("--login", choices=ISSUER_LOGINS, required=True)
        command.add_argument("--principal", type=UUID, required=True)
    for command in (grant, revoke, bind, unbind):
        command.add_argument("--operator", required=True)
        command.add_argument("--approval-ref", required=True)
    for command in (grant, listing):
        command.add_argument("--tenant", type=UUID, required=True)
        command.add_argument("--knowledge-base", type=UUID, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    url = os.environ.get(CREDENTIAL)
    if not url:
        print(json.dumps({"status": "REFUSED", "code": "credential_missing"}))
        return 1
    # Any PostgreSQL URL form is accepted; the installed synchronous driver is used.
    engine = create_engine(make_url(url).set(drivername="postgresql+psycopg"))
    try:
        with Session(engine) as session, session.begin():
            result: dict[str, object]
            if args.command == "grant":
                capability, revision = grant_capability(
                    session,
                    principal_id=args.principal,
                    scope=(args.tenant, args.knowledge_base),
                    action=OperatorAction(args.action),
                    target_id=args.target,
                    expires_at=args.expires_at,
                    operator=args.operator,
                    approval_ref=args.approval_ref,
                )
                result = {"capability_id": str(capability), "revision": revision}
            elif args.command == "revoke":
                revision = revoke_capability(
                    session,
                    args.capability,
                    operator=args.operator,
                    approval_ref=args.approval_ref,
                )
                result = {"capability_id": str(args.capability), "revision": revision}
            elif args.command in ("bind-issuer", "unbind-issuer"):
                change = bind_issuer if args.command == "bind-issuer" else unbind_issuer
                change(
                    session,
                    args.login,
                    args.principal,
                    operator=args.operator,
                    approval_ref=args.approval_ref,
                )
                result = {"login": args.login, "principal_id": str(args.principal)}
            else:
                rows = list_capabilities(session, (args.tenant, args.knowledge_base))
                result = {"capabilities": rows}
    except DBAPIError as exc:
        # Only the function's own stable code is printed, never the statement.
        found = _CODE.search(str(exc.orig))
        print(json.dumps({"status": "REFUSED", "code": found[0] if found else "unavailable"}))
        return 1
    except SQLAlchemyError:
        print(json.dumps({"status": "REFUSED", "code": "unavailable"}))
        return 1
    finally:
        engine.dispose()
    print(json.dumps({"status": "OK", **result}, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
