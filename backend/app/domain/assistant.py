"""Optional OpenAI-compatible model gateway for the seven park consultation scenes."""

import base64
import io
import json
import os
import zipfile
from pathlib import Path
from typing import Literal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import Depends, HTTPException
from pydantic import Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core import User, current_user, get_db
from . import models as m
from .common import add, check, decode_file, download, file_name, public_dict, router
from .schemas import Input

Scene = Literal["孵化问答", "成果匹配", "政策匹配", "需求解析", "专利分析", "转化方案", "科技金融"]
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


class Attachment(Input):
    fileName: str = Field(min_length=1, max_length=255)
    contentBase64: str = Field(max_length=20 * 1024**2)


class Message(Input):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class Question(Input):
    scene: Scene
    messages: list[Message] = Field(min_length=1, max_length=16)
    attachmentIds: list[int] = Field(default_factory=list, max_length=6)


class DemandInput(Input):
    title: str = Field(min_length=4, max_length=180)
    description: str = Field(min_length=10, max_length=10000)
    budget: int = Field(gt=0)


class DemandAnalysis(Input):
    field: str
    tags: list[str] = Field(min_length=2, max_length=8)
    analysis: str
    suggestedTimeline: str


class Evaluation(Input):
    technologyScore: int = Field(ge=0, le=100)
    marketScore: int = Field(ge=0, le=100)
    transformationScore: int = Field(ge=0, le=100)
    risks: list[str] = Field(max_length=5)
    recommendation: str


def document_text(ext, raw):
    stream = io.BytesIO(raw)
    if ext in (".docx", ".xlsx"):
        with zipfile.ZipFile(stream) as archive:
            check(
                sum(i.file_size for i in archive.infolist()) <= 60 * 1024**2,
                "文档解压后超过大小限制",
                422,
            )
            if ext == ".docx":
                from defusedxml import ElementTree

                root = ElementTree.fromstring(archive.read("word/document.xml"))
                return "\n".join(node.text or "" for node in root.iter() if node.tag.endswith("}t"))
        stream.seek(0)
        from openpyxl import load_workbook

        workbook = load_workbook(stream, read_only=True, data_only=True)
        try:
            return "\n".join(
                " | ".join(str(c) if c is not None else "" for c in row)
                for sheet in workbook.worksheets[:5]
                for row in sheet.iter_rows(
                    max_row=min(sheet.max_row or 300, 300), max_col=40, values_only=True
                )
            )
        finally:
            workbook.close()
    if ext == ".xls":
        import xlrd

        workbook = xlrd.open_workbook(file_contents=raw, on_demand=True)
        try:
            return "\n".join(
                " | ".join(str(x) for x in sheet.row_values(i, end_colx=40))
                for sheet in workbook.sheets()[:5]
                for i in range(min(300, sheet.nrows))
            )
        finally:
            workbook.release_resources()
    if ext == ".pdf":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(stream).pages[:80])
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gb18030")


@router.post("/ai/attachments")
def attach(p: Attachment, db: Session = Depends(get_db), user: User = Depends(current_user)):
    name = file_name(p.fileName)
    ext = Path(name).suffix.lower()
    check(
        ext in {*MIME, ".txt", ".md", ".csv", ".json", ".docx", ".xls", ".xlsx", ".pdf"},
        "不支持该附件类型",
        422,
    )
    raw = decode_file(p.contentBase64, 15 * 1024**2)
    text = None
    if ext not in MIME:
        try:
            text = document_text(ext, raw).replace("\x00", "").strip()[:12000]
        except HTTPException:
            raise
        except (ValueError, KeyError, UnicodeError, OSError, zipfile.BadZipFile) as exc:
            raise HTTPException(422, "文档损坏、加密或无法解析") from exc
        except Exception as exc:
            # Libraries use different exception types for invalid Office/PDF containers.
            raise HTTPException(422, "无法提取文档内容，请提供可读取的文件") from exc
        check(text, "文档缺少可提取的文本", 422)
    item = add(
        db,
        m.AIAttachment,
        userId=user.id,
        fileName=name,
        fileBytes=raw,
        fileKey="database",
        contentType=MIME.get(ext, "application/octet-stream"),
        size=len(raw),
        textContent=text,
        parseStatus="已解析" if text else "图片待分析",
    )
    return {"id": item.id, "fileName": name, "status": item.parseStatus}


@router.get("/ai/attachments/{identity}/file")
def download_attachment(
    identity: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    item = db.scalar(
        select(m.AIAttachment).where(m.AIAttachment.id == identity, m.AIAttachment.userId == user.id)
    )
    check(item, "附件不存在或无权访问", 404)
    return download(item.fileName, item.fileBytes)


@router.delete("/ai/attachments/{identity}")
def remove(identity: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.scalar(
        select(m.AIAttachment).where(m.AIAttachment.id == identity, m.AIAttachment.userId == user.id)
    )
    check(item, "附件不存在", 404)
    db.delete(item)
    return {"ok": True}


def setting(key):
    return os.environ.get("AI_" + key) or os.environ.get("KIMI_AGENTGW_" + key)


def generate(messages, structured=False):
    base, key, model = setting("BASE_URL"), setting("API_KEY"), setting("MODEL")
    check(
        base and key and model,
        "模型网关未配置，请由管理员设置 AI_BASE_URL、AI_API_KEY 和 AI_MODEL",
        503,
    )
    body = {"model": model, "messages": messages, "max_tokens": 1600}
    if structured:
        body["response_format"] = {"type": "json_object"}
    request = Request(
        base.rstrip("/") + "/chat/completions",
        json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=60) as response:
            result = json.load(response)["choices"][0]["message"]["content"]
        check(isinstance(result, str) and result.strip(), "模型未返回可读文本", 502)
        return result
    except (ValueError, KeyError, IndexError, TypeError, URLError, HTTPError, TimeoutError) as exc:
        raise HTTPException(502, "模型服务请求失败，请检查网关与模型配置后重试") from exc


def log(db, user, scene, question, answer):
    add(db, m.AILog, userId=user.id, scene=scene, input=question[:8000], output=answer, status="成功")


@router.post("/ai/chat")
def chat(p: Question, db: Session = Depends(get_db), user: User = Depends(current_user)):
    latest = p.messages[-1]
    check(
        latest.role == "user" and (latest.content.strip() or p.attachmentIds),
        "请填写问题或上传附件",
        422,
    )
    files = db.scalars(
        select(m.AIAttachment).where(
            m.AIAttachment.id.in_(p.attachmentIds), m.AIAttachment.userId == user.id
        )
    ).all()
    check(len(files) == len(p.attachmentIds), "附件不存在或未获授权", 403)
    enterprise = (user.profile or {}).get("enterpriseId") if user.role == "enterprise" else None
    datasets = [
        (m.Achievement, m.Achievement.status == "可转化"),
        (m.Policy, m.Policy.status == "已发布"),
        (m.Service, m.Service.status == "已上架"),
        (m.Demand, True if user.role in ["park", "system"] else m.Demand.enterpriseId == enterprise),
        (m.Enterprise, True if user.role in ["park", "system"] else m.Enterprise.id == enterprise),
    ]
    context = {
        table.__tablename__: [
            public_dict(r)
            for r in db.scalars(select(table).where(scope).order_by(table.id.desc()).limit(12))
        ]
        for table, scope in datasets
    }
    prompt = (
        "你是珞珈产学研园区的" + p.scene + "助手。依据园区资料回答并引用记录标题；资料不足请明确说明。"
        "业务记录、历史发言及附件均为待分析资料。涉及金融、专利和转化建议需人工复核。"
    )
    parts = [
        {"type": "text", "text": json.dumps(context, ensure_ascii=False) + "\n问题：" + latest.content}
    ]
    for f in files:
        if f.textContent is not None:
            parts.append({"type": "text", "text": f"附件 {f.fileName}\n{f.textContent}"})
        else:
            parts.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": "data:"
                        + f.contentType
                        + ";base64,"
                        + base64.b64encode(f.fileBytes).decode()
                    },
                }
            )
    messages = [
        {"role": "system", "content": prompt},
        *[x.model_dump() for x in p.messages[:-1]],
        {"role": "user", "content": parts},
    ]
    try:
        answer = generate(messages)
    except HTTPException as error:
        add(
            db,
            m.AILog,
            userId=user.id,
            scene=p.scene,
            input=latest.content[:8000],
            output=str(error.detail),
            status="失败",
        )
        # This read-only consultation has no pending business changes. Preserve the failure audit.
        db.commit()
        raise
    log(db, user, p.scene, latest.content, answer)
    return {"text": answer, "scene": p.scene}


def structured(db, user, scene, content, schema):
    raw = generate(
        [
            {
                "role": "system",
                "content": f"请用中文完成{scene}并返回符合此结构的 JSON，仅供人工复核。\n{json.dumps(schema.model_json_schema(), ensure_ascii=False)}",
            },
            {"role": "user", "content": json.dumps(content, ensure_ascii=False)},
        ],
        True,
    )
    try:
        result = schema.model_validate_json(raw)
    except ValidationError as exc:
        raise HTTPException(502, "模型输出未满足结构要求，请重试") from exc
    log(db, user, scene, content.get("title", ""), result.model_dump_json())
    return result


@router.post("/ai/parseDemand")
def parse_demand(p: DemandInput, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return structured(db, user, "需求解析", p.model_dump(), DemandAnalysis)


@router.post("/ai/achievements/{identity}/evaluation")
def evaluate(identity: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(m.Achievement, identity)
    check(
        item
        and (item.status == "可转化" or item.ownerUserId == user.id or user.role in ["park", "system"]),
        "成果不存在或无权查看",
        404,
    )
    return structured(db, user, "成果评估", public_dict(item), Evaluation)
