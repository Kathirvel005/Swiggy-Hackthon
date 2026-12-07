"""Authenticated WebSocket route for group real-time synchronization."""

import jwt
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status

from app.core.security import decode_token
from app.database.session import SessionLocal
from app.models.group import Group, GroupMember
from app.models.user import User
from app.services.cart_service import build_group_cart_snapshot
from app.websocket.manager import ws_manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/groups/{group_id}")
async def group_websocket(
    websocket: WebSocket,
    group_id: str,
    token: str = Query(default=""),
):
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Missing auth token")
        return

    try:
        claims = decode_token(token)
        if claims.get("type") != "access":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token type")
            return
        user_id = claims.get("sub")
        if not user_id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid token subject")
            return
    except jwt.PyJWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Invalid or expired token")
        return

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
        group = db.query(Group).filter(Group.id == group_id).first()
        if not user or not group:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Group or user not found")
            return
        membership = (
            db.query(GroupMember)
            .filter(
                GroupMember.group_id == group_id,
                GroupMember.user_id == user.id,
                GroupMember.status == "active",
            )
            .first()
        )
        if not membership and user.role != "platform_admin":
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Not a group member")
            return

        initial_cart = build_group_cart_snapshot(db, group_id)
    finally:
        db.close()

    await ws_manager.connect(group_id, websocket)
    try:
        await websocket.send_json(
            {
                "event": "connected",
                "group_id": group_id,
                "cart": initial_cart.model_dump(mode="json"),
            }
        )
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_json({"event": "pong"})
    except WebSocketDisconnect:
        await ws_manager.disconnect(group_id, websocket)
    except Exception:
        await ws_manager.disconnect(group_id, websocket)
