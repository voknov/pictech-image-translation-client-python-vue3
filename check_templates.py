"""在运行中的本机示例上验证水印模板，只清理本次创建的临时记录。"""
import argparse
import uuid

import requests

ROOT = "http://127.0.0.1:8000"
PATH = "/api/editor/templates/watermark"
SETTINGS = {
    "type": "text", "text": "我的品牌", "image": "", "color": "#ffffff",
    "opacity": 65, "size": 18, "rotation": 0, "placement": "bottom-right",
    "position": {"xEdge": "right", "xRatio": 0.15, "yEdge": "bottom", "yRatio": 0.1},
}


def check_templates(client, root="", sub_account_id=""):
    def call(method, path, expected, **kwargs):
        if sub_account_id:
            kwargs["params"] = {"subAccountId": sub_account_id}
        if root:
            kwargs["timeout"] = 15
        response = client.request(method, root + path, **kwargs)
        result = response.json()
        if response.status_code != expected or result.get("Code") != expected:
            raise RuntimeError(f"{method} {path} 返回 {response.status_code}，{result.get('Message', '响应格式异常')}")
        print(f"{method} {path}  {expected}")
        return result.get("Data")

    name = "接入测试-" + uuid.uuid4().hex
    payload = {"name": name, "settings": SETTINGS}
    item = call("POST", PATH, 201, json=payload)
    key = item["id"]
    if not isinstance(key, str) or not key.isdecimal() or item.get("name") != name:
        raise RuntimeError("创建结果缺少正确的模板名称或 ID，已停止清理")
    detail_path = f"{PATH}/{key}"
    try:
        entries = call("GET", PATH, 200)
        if not any(row["id"] == key and row["name"] == name for row in entries):
            raise RuntimeError("列表缺少刚创建的模板")
        detail = call("GET", detail_path, 200)
        if detail["settings"] != SETTINGS or detail["name"] != name:
            raise RuntimeError("读取的模板内容或相对位置不一致")
        call("POST", PATH, 409, json=payload)
    finally:
        call("DELETE", detail_path, 200)
    call("GET", detail_path, 404)
    print("水印模板测试通过，已删除本次测试记录。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="验证指定子账号的水印模板接口")
    parser.add_argument("--sub-account-id", default="", help="子账号 ID，省略时使用主账号")
    args = parser.parse_args()
    try:
        with requests.Session() as session:
            mode = session.get(ROOT + "/api/demo/status", timeout=5).json()["mode"]
            print("本地内存演示" if mode == "demo" else "PicTech 接口测试")
            check_templates(session, ROOT, args.sub_account_id.strip())
    except (requests.RequestException, RuntimeError, ValueError, KeyError) as error:
        raise SystemExit(f"测试失败，请检查本机后端和账号配置。{error}")
