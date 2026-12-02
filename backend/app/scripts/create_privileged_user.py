import argparse
from getpass import getpass

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models.user import User
from app.models.audit import AuditLog
from app.services.passwords import hash_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create an AmanatVote admin or auditor account.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", choices=("admin", "auditor"), required=True)
    args = parser.parse_args()

    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured. Set backend/.env first.")
    password = getpass("Password (minimum 12 characters): ")
    confirm = getpass("Confirm password: ")
    if len(password) < 12 or password != confirm:
        raise SystemExit("Passwords must match and contain at least 12 characters.")

    with SessionLocal() as db:
        email = args.email.strip().lower()
        if db.scalar(select(User.id).where(User.email == email)):
            raise SystemExit("An account with this email already exists.")
        user = User(full_name=" ".join(args.name.split()), email=email, password_hash=hash_password(password), role=args.role)
        db.add(user)
        db.flush()
        db.add(AuditLog(
            actor_user_id=None,
            action="privileged_account.provisioned",
            entity_type="user",
            entity_id=str(user.id),
            event_data={"role": args.role, "provisioning": "trusted_cli"},
        ))
        db.commit()
    print(f"Created {args.role} account for {email}")


if __name__ == "__main__":
    main()
