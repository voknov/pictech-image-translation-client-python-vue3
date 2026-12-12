"""为 2.0.8 编辑器提供同源模板接口，按每次请求的子账号签名。"""
from typing import Annotated, Literal, Optional

import requests
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from backend.app.clients.pictech_api_client import pictech_client

router = APIRouter(tags=["编辑器模板"])
Kind = Literal["watermark", "dimension"]
MAX_BODY = 256_000
NO_STORE = {"Cache-Control": "no-store"}
SIGNATURE_HEADERS = ("AccountId", "Timestamp", "Signature")


async def resolve_sub_account(request: Request, subAccountId: str = "") -> str:
    """标准接口从查询参数取值，插件兼容路径从同名路径参数取值。"""
    values = request.query_params.getlist("subAccountId")
    if len(values) > 1 or (values and "subAccountId" in request.path_params):
        raise HTTPException(400, "每次请求只能指定一个子账号")
    sub = subAccountId.strip()
    if len(sub) > 100:
        raise HTTPException(400, "子账号 ID 最长 100 个字符")
    # 本机演示允许直接指定 ID。接入多人系统时应在这里按登录态核验子账号归属。
    return sub


SubAccount = Annotated[str, Depends(resolve_sub_account)]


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
async def template_collection(kind: Kind, request: Request, sub: SubAccount):
    return await _forward(request, kind, sub)


@router.get("/{kind}/{template_id}", summary="读取模板设置")
@router.delete("/{kind}/{template_id}", summary="删除指定模板")
async def template_resource(kind: Kind, template_id: int, request: Request, sub: SubAccount):
    return await _forward(request, kind, sub, template_id)


async def _forward(request: Request, kind: Kind, sub: str, template_id: Optional[int] = None):
    path = f"/api/editor/templates/{kind}"
    if template_id is not None:
        if template_id <= 0:
            return _error(400, "模板 ID 必须为正整数")
        path += f"/{template_id}"

    credentials = {k: request.headers[k] for k in SIGNATURE_HEADERS if k in request.headers}
    main = pictech_client.api_key
    if not main or not pictech_client.base_url:
        return _error(503, "请在 backend/.env 配置 PicTech API 地址和账号并重启后端")
    requested_main = request.query_params.get("mainAccountId", "").strip()
    if requested_main and requested_main != main:
        return _error(401, "模板主账号必须与 PICOTECH_API_KEY 一致")
    scope = {"subAccountId": sub} if sub else {}
    if credentials:
        # 仅透传同一主账号的完整签名，保留签名覆盖的原始账号参数。
        if not all(credentials.get(k, "").strip() for k in SIGNATURE_HEADERS):
            return _error(401, "请提供完整的 PicTech API 签名")
        if credentials["AccountId"] != main:
            return _error(401, "签名账号必须与 PICOTECH_API_KEY 一致")
        if requested_main:
            scope["mainAccountId"] = requested_main
    else:
        if not pictech_client.secret_key:
            return _error(503, "请在 backend/.env 配置 PICOTECH_SECRET 并重启后端")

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
