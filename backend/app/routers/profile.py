"""Self-service profile: edit extras, change password, upload avatar."""

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import User
from app.schemas import PasswordChange, ProfileUpdate, UserOut
from app.services.audit import write_audit

router = APIRouter(prefix="/api/me", tags=["profile"])

AVATAR_DIR = Path(__file__).resolve().parent.parent / "static" / "avatars"
ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_AVATAR_BYTES = 2 * 1024 * 1024


def serialize_user(user: User) -> UserOut:
    avatar_url = None
    if user.avatar_path:
        name = Path(user.avatar_path).name
        avatar_url = f"/static/avatars/{name}"
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
        is_active=user.is_active,
        last_login=user.last_login,
        job_title=user.job_title,
        department=user.department,
        bio=user.bio,
        avatar_url=avatar_url,
    )


@router.get("", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.patch("/profile", response_model=UserOut)
def update_profile(
    body: ProfileUpdate,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Edit profile fields except full_name, email, and phone (locked)."""
    # Reject any attempt to sneak locked fields via raw body (extra=forbid on schema)
    if body.job_title is not None:
        user.job_title = body.job_title
    if body.department is not None:
        user.department = body.department
    if body.bio is not None:
        user.bio = body.bio

    write_audit(
        db,
        action="profile_update",
        resource_type="user",
        resource_id=str(user.id),
        details={"fields": [k for k, v in body.model_dump().items() if v is not None]},
        actor=user,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.post("/password")
def change_password(
    body: PasswordChange,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=400, detail="New password must be different")

    user.hashed_password = hash_password(body.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    write_audit(
        db,
        action="password_change",
        resource_type="user",
        resource_id=str(user.id),
        details={},
        actor=user,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"ok": True, "detail": "Password updated"}


@router.post("/avatar", response_model=UserOut)
async def upload_avatar(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    file: UploadFile = File(...),
):
    content_type = (file.content_type or "").lower()
    ext = ALLOWED_TYPES.get(content_type)
    if not ext:
        raise HTTPException(status_code=400, detail="Avatar must be JPEG, PNG, or WebP")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=400, detail="Avatar must be 2MB or smaller")

    AVATAR_DIR.mkdir(parents=True, exist_ok=True)
    # Remove previous avatar variants for this user
    for old in AVATAR_DIR.glob(f"{user.id}.*"):
        try:
            old.unlink()
        except OSError:
            pass

    dest = AVATAR_DIR / f"{user.id}{ext}"
    dest.write_bytes(data)
    user.avatar_path = f"avatars/{dest.name}"

    write_audit(
        db,
        action="avatar_upload",
        resource_type="user",
        resource_id=str(user.id),
        details={"file": dest.name, "bytes": len(data)},
        actor=user,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)
