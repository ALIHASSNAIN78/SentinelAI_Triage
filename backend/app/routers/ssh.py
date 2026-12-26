"""Authenticated Admin-only in-browser OpenSSH WebSocket bastion."""

import asyncio
import json
import threading
from typing import Optional

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.auth import COOKIE_NAME, decode_token
from app.database import SessionLocal
from app.models import Machine, Role, User
from app.services.audit import write_audit

router = APIRouter(prefix="/api/admin", tags=["ssh"])


def _authenticate_ws(ws: WebSocket, db: Session) -> Optional[User]:
    token = ws.cookies.get(COOKIE_NAME) or ws.query_params.get("token")
    if not token:
        return None
    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
    except (HTTPException, KeyError, ValueError):
        return None
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user or user.role != Role.ADMIN:
        return None
    return user


@router.websocket("/ssh/{machine_id}")
async def ssh_websocket(ws: WebSocket, machine_id: int):
    """Bridge an authenticated Admin browser terminal to the machine's OpenSSH server."""
    await ws.accept()
    db = SessionLocal()
    client = None
    channel = None
    ssh_user = None
    machine = None
    admin = None
    stop_event = threading.Event()

    try:
        admin = _authenticate_ws(ws, db)
        if not admin:
            await ws.send_text("\r\n\x1b[31m[ERROR] Admin authentication required.\x1b[0m\r\n")
            await ws.close(code=1008)
            return

        machine = db.query(Machine).filter(Machine.id == machine_id).first()
        if not machine:
            await ws.send_text("\r\n\x1b[31m[ERROR] Machine not found in inventory.\x1b[0m\r\n")
            await ws.close(code=1008)
            return

        # Receive SSH credentials in the first JSON frame (never in the URL)
        raw_auth = await asyncio.wait_for(ws.receive_text(), timeout=60)
        creds = json.loads(raw_auth)
        ssh_user = str(creds.get("username", "")).strip()
        ssh_password = str(creds.get("password", ""))
        port = int(creds.get("port") or 22)
        cols = max(20, min(300, int(creds.get("cols") or 120)))
        rows = max(10, min(120, int(creds.get("rows") or 32)))

        if not ssh_user or not ssh_password:
            await ws.send_text("\r\n\x1b[31m[ERROR] SSH username and password are required.\x1b[0m\r\n")
            await ws.close(code=1008)
            return
        if port < 1 or port > 65535:
            await ws.send_text("\r\n\x1b[31m[ERROR] Invalid SSH port.\x1b[0m\r\n")
            await ws.close(code=1008)
            return

        try:
            import paramiko
        except ImportError:
            await ws.send_text(
                "\r\n\x1b[31m[ERROR] paramiko is not installed in the backend container.\r\n"
                "Run: sudo docker compose up --build -d\x1b[0m\r\n"
            )
            await ws.close(code=1011)
            return

        await ws.send_text(f"\x1b[36mConnecting via OpenSSH to {ssh_user}@{machine.ip_address}:{port} ...\x1b[0m\r\n")

        def _connect():
            c = paramiko.SSHClient()
            c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            c.connect(
                hostname=machine.ip_address,
                port=port,
                username=ssh_user,
                password=ssh_password,
                timeout=12,
                allow_agent=False,
                look_for_keys=False,
            )
            ch = c.invoke_shell(term="xterm-256color", width=cols, height=rows)
            return c, ch

        try:
            client, channel = await asyncio.to_thread(_connect)
        except Exception as exc:
            await ws.send_text(f"\r\n\x1b[31m[SSH FAILED] {exc}\x1b[0m\r\n")
            await ws.close(code=1011)
            return

        write_audit(
            db,
            action="ssh_session_start",
            resource_type="machine",
            resource_id=str(machine.id),
            details={
                "hostname": machine.hostname,
                "ip_address": machine.ip_address,
                "port": port,
                "ssh_user": ssh_user,
            },
            actor=admin,
            ip_address=ws.client.host if ws.client else None,
        )
        db.commit()

        loop = asyncio.get_running_loop()

        def _reader():
            while not stop_event.is_set():
                try:
                    if channel.recv_ready():
                        data = channel.recv(4096)
                        if not data:
                            break
                        text = data.decode("utf-8", errors="replace")
                        asyncio.run_coroutine_threadsafe(ws.send_text(text), loop)
                    elif channel.exit_status_ready() or channel.closed:
                        break
                    else:
                        stop_event.wait(0.02)
                except Exception:
                    break
            stop_event.set()
            try:
                asyncio.run_coroutine_threadsafe(ws.close(), loop)
            except Exception:
                pass

        reader_thread = threading.Thread(target=_reader, daemon=True)
        reader_thread.start()

        while not stop_event.is_set():
            try:
                msg = await ws.receive_text()
            except WebSocketDisconnect:
                break
            if msg.startswith('{"type":"resize"'):
                try:
                    payload = json.loads(msg)
                    c = max(20, min(300, int(payload.get("cols", 120))))
                    r = max(10, min(120, int(payload.get("rows", 32))))
                    channel.resize_pty(width=c, height=r)
                    continue
                except Exception:
                    pass
            channel.send(msg)
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await ws.send_text(f"\r\n\x1b[31m[ERROR] {exc}\x1b[0m\r\n")
        except Exception:
            pass
    finally:
        stop_event.set()
        if channel is not None:
            try:
                channel.close()
            except Exception:
                pass
        if client is not None:
            try:
                client.close()
            except Exception:
                pass
        if admin and machine and ssh_user:
            try:
                write_audit(
                    db,
                    action="ssh_session_end",
                    resource_type="machine",
                    resource_id=str(machine.id),
                    details={"hostname": machine.hostname, "ssh_user": ssh_user},
                    actor=admin,
                    ip_address=ws.client.host if ws.client else None,
                )
                db.commit()
            except Exception:
                db.rollback()
        db.close()
