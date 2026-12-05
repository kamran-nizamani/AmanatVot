#!/usr/bin/env python3
"""Create an admin / auditor / researcher account (the only way to make the first admin).

    DATABASE_URL=... python scripts/create_account.py --email a@campus.edu --role admin
The password is read from the AMANATVOTE_NEW_PASSWORD env var or prompted for; it is never a CLI argument.
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.accounts import PRIVILEGED_ROLES, AccountExists, create_account  # noqa: E402
from shared.db import PgDBManager  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", required=True)
    ap.add_argument("--role", required=True, choices=PRIVILEGED_ROLES)
    ap.add_argument("--name", default="")
    args = ap.parse_args()
    password = os.environ.get("AMANATVOTE_NEW_PASSWORD") or getpass.getpass("Password (12+ chars): ")
    try:
        res = create_account(PgDBManager(), email=args.email, password=password, role=args.role, full_name=args.name)
    except (ValueError, AccountExists) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"created {res['role']} account {args.email} (user_id {res['user_id']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
