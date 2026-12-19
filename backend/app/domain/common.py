import base64
import binascii
from datetime import datetime, timezone
from inspect import signature
from pathlib import PurePosixPath
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import User, current_user, emit, get_db
from . import models as m

router = APIRouter()
operations = []
ROLES = ("enterprise", "park", "provider", "university", "system")
MANAGERS = ("park", "system")


def check(ok, message, status=409):
    if not ok:
        raise HTTPException(status, message)


def row(db, model, identity):
    value = db.scalar(
        select(model)
        .where(model.id == identity)
        .execution_options(populate_existing=True)
        .with_for_update()
    )
    check(value is not None, "记录不存在", 404)
    return value


def add(db, model, **fields):
    value = model(**fields)
    db.add(value)
    db.flush()
    return value


def change(value, fields):
    for key, item in fields.items():
        setattr(value, key, item)
    return value


def state(value, *allowed):
    check(value.status in allowed, "当前状态不支持此操作，请刷新工作台")


def company(user):
    identity = (user.profile or {}).get("enterpriseId")
    check(identity and user.role == "enterprise", "请先提交入驻申请并完成审核", 403)
    return identity


def owned(user, value):
    if user.role == "enterprise":
        check(value.enterpriseId == company(user), "无权操作该企业的记录", 403)
    return value


def notice(db, title, content, view, **audience):
    add(db, m.Notice, title=title, content=content, link=f"/workspace/{view}", **audience)


def public_dict(value):
    fields = {}
    for col in value.__table__.columns:
        if col.key in {"fileBytes", "fileKey"}:
            continue
        item = getattr(value, col.key)
        fields[col.key] = item.isoformat() + "Z" if isinstance(item, datetime) else item
    return fields


def command(title, roles, view, collection=None, key="id", states=()):
    """Expose the same validated operation and allowed form to the API and Vue client."""

    def register(handler):
        schema = signature(handler).parameters["p"].annotation
        action = schema.__name__[0].lower() + schema.__name__[1:]
        operations.append(
            dict(
                action=action,
                title=title,
                roles=roles,
                view=view,
                collection=collection,
                key=key,
                states=states,
                schema=schema.model_json_schema(),
            )
        )

        def endpoint(p: schema, db: Session = Depends(get_db), user: User = Depends(current_user)):
            # Serialize changes made by the same actor, e.g. parallel form submissions.
            user = row(db, User, user.id)
            check(user.role in roles, "当前身份无权执行此操作", 403)
            result = handler(db, user, p)
            identity = getattr(result, "id", getattr(p, key, None))
            add(
                db,
                m.Audit,
                userId=user.id,
                role=user.role,
                action=title,
                module=view,
                entityId=str(identity) if identity is not None else None,
                detail=title,
            )
            emit(db, "campus." + action, {"actorId": user.id, "recordId": identity})
            return {"ok": True, "id": identity}

        endpoint.__name__ = action
        router.add_api_route(
            "/platform/" + action, endpoint, methods=["POST"], tags=["园区业务"], summary=title
        )
        return handler

    return register


def date_utc(value):
    return (
        value.replace(tzinfo=None)
        if value.tzinfo is None
        else value.astimezone(timezone.utc).replace(tzinfo=None)
    )


def decode_file(value, limit):
    check(len(value) <= (limit + 2) // 3 * 4, "附件超过大小限制", 413)
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, "附件编码无效")
    check(0 < len(raw) <= limit, "附件为空或超过大小限制", 422)
    return raw


def file_name(name):
    name = PurePosixPath(name.replace("\\", "/")).name.strip()
    check(name and not any(ord(c) < 32 for c in name), "附件名称无效", 422)
    return name[:255]


def download(name, content):
    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(name, safe=""),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )
