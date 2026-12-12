"""为 2.0.8 编辑器提供同源模板接口。账号范围由可信后端确定。"""
from typing import Literal, Optional

import requests
from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from backend.app import config
from backend.app.clients.pictech_api_client import pictech_client

router = APIRouter(prefix="/api/editor/templates", tags=["编辑器模板"])
Kind = Literal["watermark", "dimension"]
MAX_BODY = 256_000
NO_STORE = {"Cache-Control": "no-store"}
SIGNATURE_HEADERS = ("AccountId", "Timestamp", "Signature")


def _error(code: int, message: str):
    return JSONResponse({"Code": code, "Message": message}, status_code=code, headers=NO_STORE)


async def read_template_body(request: Request) -> Optional[bytes]:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY:
            return None
        body.extend(chunk)
    return bytes(body)


@router.get("/{kind}", summary="列出模板，最近保存的排在前面")
@router.post("/{kind}", summary="保存新模板", status_code=201, openapi_extra={
    "requestBody": {"required": True, "content": {"application/json": {"example": {
        "name": "店铺水印",
        "settings": {
            "type": "text", "text": "PicTech", "image": "", "color": "#ffffff",
            "opacity": 65, "size": 18, "rotation": 0, "placement": "bottom-right",
        },
    }}}},
})
async def template_collection(kind: Kind, request: Request):
    return await _forward(request, kind)


@router.get("/{kind}/{template_id}", summary="读取模板设置")
@router.delete("/{kind}/{template_id}", summary="删除指定模板")
async def template_resource(kind: Kind, template_id: int, request: Request):
    return await _forward(request, kind, template_id)


async def _forward(request: Request, kind: Kind, template_id: Optional[int] = None):
    path = f"/api/editor/templates/{kind}"
    if template_id is not None:
        if template_id <= 0:
            return _error(400, "模板 ID 必须为正整数")
        path += f"/{template_id}"

    credentials = {k: request.headers[k] for k in SIGNATURE_HEADERS if k in request.headers}
    scope = {k: request.query_params[k].strip() for k in ("mainAccountId", "subAccountId")
             if k in request.query_params}
    if credentials:
        # 独立的服务端调用方可以自行签名。只透传完整签名，交给 PicTech 验证。
        if not all(credentials.get(k, "").strip() for k in SIGNATURE_HEADERS):
            return _error(401, "请提供完整的 PicTech API 签名")
    else:
        if not (pictech_client.base_url and pictech_client.api_key and pictech_client.secret_key):
            return _error(503, "请在 backend/.env 配置 PicTech API 地址和账号密钥并重启后端")
        # 本示例只有一个可信账号范围。接入登录系统时在此从登录态读取并核验主、子账号。
        main = config.PICOTECH_MAIN_ACCOUNT_ID or pictech_client.api_key
        sub = config.PICOTECH_SUB_ACCOUNT_ID or main
        if scope.get("mainAccountId") not in (None, "", main) or scope.get("subAccountId") not in (None, "", sub):
            return _error(401, "切换账号范围需要服务端签名")
        scope = {"mainAccountId": config.PICOTECH_MAIN_ACCOUNT_ID, "subAccountId": config.PICOTECH_SUB_ACCOUNT_ID}
        scope = {key: value for key, value in scope.items() if value}

    body = await read_template_body(request) if request.method == "POST" else b""
    if body is None:
        return _error(413, "模板过大")
    try:
        response = await run_in_threadpool(
            pictech_client.request_editor_template, request.method, path, scope, body, credentials or None,
        )
    except requests.RequestException:
        return _error(503, "暂时无法连接 PicTech 模板服务")

    try:
        payload = response.json()
    except ValueError:
        return _error(502, "模板服务未返回 JSON，请检查 PICOTECH_BASE_URL")
    if not isinstance(payload, dict) or not isinstance(payload.get("Code"), int):
        return _error(502, "模板服务返回格式错误")
    return JSONResponse(payload, status_code=response.status_code, headers=NO_STORE)
