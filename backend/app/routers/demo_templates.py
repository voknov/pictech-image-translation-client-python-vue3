"""仅供 python run.py --demo 使用，重启进程后清空。"""
import itertools
import json
import time

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from .editor_templates import NO_STORE, SubAccount, read_template_body

router = APIRouter(prefix="/watermark", tags=["本地水印演示"])
templates_by_account = {}
ids = itertools.count(1)


def reply(code, message, data=None):
    return JSONResponse({"Code": code, "Message": message, "Data": data}, status_code=code, headers=NO_STORE)


def summary(item):
    return {key: item[key] for key in ("id", "name", "updatedAt")}


@router.get("")
async def list_templates(sub: SubAccount):
    items = templates_by_account.get(sub, {})
    return reply(200, "success", [summary(items[key]) for key in reversed(items)])


@router.post("", status_code=201)
async def create_template(request: Request, sub: SubAccount):
    body = await read_template_body(request)
    if body is None:
        return reply(413, "模板过大")
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        return reply(400, "请求体须为 JSON 对象")
    if not isinstance(payload, dict) or not isinstance(payload.get("settings"), dict):
        return reply(400, "请提供模板设置")
    name = payload.get("name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
        return reply(400, "模板名称须为 1 至 60 个字符")
    items = templates_by_account.setdefault(sub, {})
    if any(item["name"] == name.strip() for item in items.values()):
        return reply(409, "已有同名模板，请换一个名称")
    key = str(next(ids))
    item = {"id": key, "name": name.strip(), "settings": payload["settings"], "updatedAt": int(time.time() * 1000)}
    items[key] = item
    return reply(201, "模板已保存", summary(item))


@router.get("/{template_id}")
async def get_template(template_id: str, sub: SubAccount):
    item = templates_by_account.get(sub, {}).get(template_id)
    return reply(200, "success", item) if item else reply(404, "模板不存在")


@router.delete("/{template_id}")
async def delete_template(template_id: str, sub: SubAccount):
    items = templates_by_account.get(sub, {})
    if items.pop(template_id, None) is None:
        return reply(404, "模板不存在")
    if not items:
        del templates_by_account[sub]
    return reply(200, "模板已删除")
