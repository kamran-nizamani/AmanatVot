from fastapi import APIRouter, Depends
from app.core.security import require_roles
from app.models.user import User

router = APIRouter(prefix="/auditor", tags=["Auditor"])


@router.get("/profile")
def auditor_profile(auditor: User = Depends(require_roles("auditor"))) -> dict:
    return {"user": {"id": str(auditor.id), "full_name": auditor.full_name, "email": auditor.email, "role": auditor.role}}
