"""FastAPI 同时提供同源接口和编译后的前端。"""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app import config
from backend.app.routers import editor_templates, translate

app = FastAPI(title="PicTech 图片编辑器接入示例", version="2.0.8")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

local_demo = os.getenv("PICTECH_LOCAL_DEMO") == "1"


@app.get("/api/demo/status", summary="查看示例运行模式")
def demo_status():
    configured = bool(config.PICOTECH_BASE_URL and config.PICOTECH_API_KEY and config.PICOTECH_SECRET)
    return {"mode": "demo" if local_demo else "pictech", "configured": configured and not local_demo}


if local_demo:
    # 演示模式不注册翻译、擦除或云端模板接口，避免误用真实凭据。
    from backend.app.routers import demo_templates

    template_router = demo_templates.router
    app.post("/api/translate/save")(translate.save_state)
    app.post("/api/translate/uploadExportedImage")(translate.upload_exported_image)
    app.post("/api/translate/uploadIoInpaintImage")(translate.upload_io_inpaint_image)
else:
    app.include_router(translate.router)
    template_router = editor_templates.router

app.include_router(template_router, prefix="/api/editor/templates")
# 2.0.8 会在基础地址后追加 /watermark 和模板 ID，使用路径前缀携带子账号。
app.include_router(template_router, prefix="/api/editor/subaccounts/{subAccountId}/templates", include_in_schema=False)

os.makedirs(config.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=config.UPLOAD_DIR), name="uploads")

# 根路径的静态资源放在所有 API 路由之后。
dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="static")
