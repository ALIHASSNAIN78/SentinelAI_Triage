from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import hash_password, require_roles
from app.database import get_db
from app.models import Machine, MachineStatus, Role, User
from app.schemas import UserCreate, UserOut
from app.services.audit import write_audit

router = APIRouter(prefix="/api/admin", tags=["admin"])


class MachineOut(BaseModel):
    id: int
    hostname: str
    display_name: str
    os_type: str
    os_version: str | None
    ip_address: str
    agent_id: str | None
    status: MachineStatus
    last_seen: datetime | None
    department: str | None

    class Config:
        from_attributes = True


@router.get("/machines", response_model=list[MachineOut])
def list_machines(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    return db.query(Machine).order_by(Machine.hostname).all()


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    return db.query(User).order_by(User.username).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    if db.query(User).filter((User.username == body.username) | (User.email == body.email)).first():
        raise HTTPException(status_code=409, detail="Username or email already exists")

    new_user = User(
        username=body.username,
        email=body.email,
        full_name=body.full_name,
        hashed_password=hash_password(body.password),
        role=body.role,
        is_active=True,
    )
    db.add(new_user)
    db.flush()
    write_audit(
        db,
        action="create_user",
        resource_type="user",
        resource_id=str(new_user.id),
        details={"username": new_user.username, "role": new_user.role.value},
        actor=admin,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(new_user)
    return new_user


@router.post("/users/{user_id}/toggle", response_model=UserOut)
def toggle_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate yourself")

    target.is_active = not target.is_active
    write_audit(
        db,
        action="toggle_user",
        resource_type="user",
        resource_id=str(target.id),
        details={"is_active": target.is_active},
        actor=admin,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(target)
    return target
