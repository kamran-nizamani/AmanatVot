from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import require_roles, require_csrf
from app.database.session import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.models.voter import Voter
from app.schemas.admin import VoterDecisionRequest

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/summary")
def summary(_admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)) -> dict:
    total = db.scalar(select(func.count(Voter.id))) or 0
    pending = db.scalar(select(func.count(Voter.id)).where(Voter.status == "pending")) or 0
    approved = db.scalar(select(func.count(Voter.id)).where(Voter.status == "approved")) or 0
    rejected = db.scalar(select(func.count(Voter.id)).where(Voter.status == "rejected")) or 0
    return {"total_voters": total, "pending_voters": pending, "approved_voters": approved, "rejected_voters": rejected}


@router.get("/voters")
def list_voters(
    status_filter: str | None = Query(default="pending", alias="status", pattern="^(pending|approved|rejected|all)$"),
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(Voter, User).join(User, Voter.user_id == User.id).order_by(Voter.submitted_at.desc())
    if status_filter != "all":
        stmt = stmt.where(Voter.status == status_filter)
    rows = db.execute(stmt).all()
    return {
        "items": [
            {
                "voter_id": str(voter.id),
                "user_id": str(user.id),
                "full_name": user.full_name,
                "email": user.email,
                "voter_identifier": voter.voter_identifier,
                "status": voter.status,
                "submitted_at": voter.submitted_at.isoformat(),
                "reviewed_at": voter.reviewed_at.isoformat() if voter.reviewed_at else None,
            }
            for voter, user in rows
        ]
    }


@router.post("/voters/{voter_id}/decision", dependencies=[Depends(require_csrf)])
def decide_voter(
    voter_id: UUID,
    payload: VoterDecisionRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    voter = db.scalar(select(Voter).where(Voter.id == voter_id).with_for_update())
    if voter is None:
        raise HTTPException(status_code=404, detail="Voter registration not found")
    if voter.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending registrations can be reviewed")
    if payload.decision == "reject" and not (payload.note or "").strip():
        raise HTTPException(status_code=422, detail="A reason is required when rejecting a registration")

    new_status = "approved" if payload.decision == "approve" else "rejected"
    voter.status = new_status
    voter.review_note = (payload.note or "").strip() or None
    voter.reviewed_by = admin.id
    voter.reviewed_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_user_id=admin.id,
        action=f"voter.registration_{new_status}",
        entity_type="voter",
        entity_id=str(voter.id),
        event_data={"status": new_status, "note_supplied": bool(voter.review_note)},
    ))
    db.commit()
    return {"message": f"Voter registration {new_status}", "voter_id": str(voter.id), "status": new_status}
