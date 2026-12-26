from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.auth import hash_password, require_roles
from app.database import get_db
from app.models import Machine, MachineStatus, Role, User
from app.policy import (
    ADMIN_MACHINES_READ,
    ADMIN_MACHINES_WRITE,
    ADMIN_USERS_READ,
    ADMIN_USERS_WRITE,
    require_can,
)
from app.schemas import MachineCreate, MachineOut, UserCreate, UserOut, UserRoleUpdate
from app.services.audit import write_audit

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _effective_status(m: Machine) -> str:
    """Derive near-real-time status from last_seen (agent heartbeats every 1s)."""
    if not m.last_seen:
        return "offline"
    age = (datetime.utcnow() - m.last_seen).total_seconds()
    if age <= 3:
        return "online"
    if age <= 6:
        return "degraded"
    return "offline"


def _machine_out(m: Machine) -> MachineOut:
    return MachineOut(
        id=m.id,
        hostname=m.hostname,
        display_name=m.display_name,
        os_type=m.os_type,
        os_version=m.os_version,
        ip_address=m.ip_address,
        agent_id=m.agent_id,
        status=_effective_status(m),
        last_seen=m.last_seen,
        department=m.department,
    )


@router.get("/machines", response_model=list[MachineOut])
def list_machines(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    require_can(user, ADMIN_MACHINES_READ)
    rows = db.query(Machine).order_by(Machine.hostname).all()
    return [_machine_out(m) for m in rows]


@router.post("/machines", response_model=MachineOut, status_code=201)
def create_machine(
    body: MachineCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    require_can(admin, ADMIN_MACHINES_WRITE)
    try:
        if db.query(Machine).filter(Machine.hostname == body.hostname).first():
            raise HTTPException(status_code=409, detail="Hostname already registered")

        machine = Machine(
            hostname=body.hostname,
            display_name=body.display_name,
            os_type=body.os_type,
            os_version=body.os_version,
            ip_address=body.ip_address,
            agent_id=body.agent_id,
            department=body.department,
            status=MachineStatus(body.status),
        )
        db.add(machine)
        db.flush()
        write_audit(
            db,
            action="create_machine",
            resource_type="machine",
            resource_id=str(machine.id),
            details={"hostname": machine.hostname, "os_type": machine.os_type},
            actor=admin,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
        db.refresh(machine)
        return _machine_out(machine)
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.delete("/machines/{machine_id}")
def delete_machine(
    machine_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    require_can(admin, ADMIN_MACHINES_WRITE)
    try:
        machine = db.query(Machine).filter(Machine.id == machine_id).first()
        if not machine:
            raise HTTPException(status_code=404, detail="Machine not found")
        hostname = machine.hostname
        db.delete(machine)
        write_audit(
            db,
            action="delete_machine",
            resource_type="machine",
            resource_id=str(machine_id),
            details={"hostname": hostname},
            actor=admin,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
        return {"deleted": True, "id": machine_id, "hostname": hostname}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.get("/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    require_can(user, ADMIN_USERS_READ)
    return db.query(User).order_by(User.username).all()


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    """
    Mass-assignment safe: only fields from UserCreate DTO are applied.
    Client cannot inject is_active, id, hashed_password, failed_login_attempts.
    """
    require_can(admin, ADMIN_USERS_WRITE)
    try:
        if db.query(User).filter((User.username == body.username) | (User.email == body.email)).first():
            raise HTTPException(status_code=409, detail="Username or email already exists")

        new_user = User(
            username=body.username,
            email=str(body.email),
            full_name=body.full_name,
            hashed_password=hash_password(body.password),
            role=body.role,
            is_active=True,  # server-controlled default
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
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.post("/users/{user_id}/toggle", response_model=UserOut)
def toggle_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    require_can(admin, ADMIN_USERS_WRITE)
    try:
        target = db.query(User).filter(User.id == user_id).with_for_update().first()
        if not target:
            raise HTTPException(status_code=404, detail="User not found")
        # Separation of duties / self-protection: admin cannot deactivate self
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
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    body: UserRoleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
):
    """Promote or demote a user to a different role."""
    require_can(admin, ADMIN_USERS_WRITE)
    try:
        target = db.query(User).filter(User.id == user_id).with_for_update().first()
        if not target:
            raise HTTPException(status_code=404, detail="User not found")
        if target.id == admin.id:
            raise HTTPException(status_code=400, detail="Cannot change your own role")

        previous = target.role.value if hasattr(target.role, "value") else str(target.role)
        target.role = body.role
        write_audit(
            db,
            action="promote_user",
            resource_type="user",
            resource_id=str(target.id),
            details={
                "username": target.username,
                "from_role": previous,
                "to_role": body.role.value,
            },
            actor=admin,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
        db.refresh(target)
        return target
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
