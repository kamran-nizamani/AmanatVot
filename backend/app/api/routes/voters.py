from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User

router = APIRouter(prefix="/voters", tags=["Voters"])


@router.get("/me")
def my_voter_record(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    if user.voter is None:
        return {"voter": None, "message": "This account does not have a voter registration record."}
    voter = user.voter
    return {
        "voter": {
            "id": str(voter.id),
            "voter_identifier": voter.voter_identifier,
            "status": voter.status,
            "submitted_at": voter.submitted_at.isoformat(),
            "reviewed_at": voter.reviewed_at.isoformat() if voter.reviewed_at else None,
            "review_note": voter.review_note,
        }
    }
