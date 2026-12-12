"""不需要 API 密钥。验证浏览器、FastAPI、PicTech 三者间的模板协议。"""
import base64
import hashlib
import hmac
import json
import unittest
from unittest.mock import patch

import requests
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.routers import demo_templates, editor_templates
from check_templates import PATH, SETTINGS, check_templates


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        account = patch.multiple(editor_templates.pictech_client, base_url="https://example.invalid/gateway/",
                                 api_key="tester", secret_key="test-secret")
        account.start()
        self.addCleanup(account.stop)
        mock = patch("backend.app.clients.pictech_api_client.requests.request")
        self.upstream = mock.start()
        self.addCleanup(mock.stop)

    def respond(self, code, data=None):
        response = requests.Response()
        response.status_code = code
        response._content = json.dumps({"Code": code, "Message": "测试响应", "Data": data}).encode()
        self.upstream.return_value = response

    def check_signature(self, method, path, raw=b"", sub=""):
        args, kwargs = self.upstream.call_args
        self.assertEqual(args, (method, "https://example.invalid/gateway" + path))
        self.assertEqual(kwargs["data"] or b"", raw)
        self.assertFalse(kwargs["allow_redirects"])
        headers = kwargs["headers"]
        self.assertEqual(headers["AccountId"], "tester")
        context = json.dumps([method, path, "", sub, hashlib.sha256(raw).hexdigest()],
                             ensure_ascii=False, separators=(",", ":")).encode()
        digest = hashlib.sha256(context).hexdigest()
        plain = f"AccountId=tester&TemplateRequest={digest}&Timestamp={headers['Timestamp']}&SecretKey=test-secret"
        signature = hmac.new(b"test-secret", plain.encode(), hashlib.sha256).digest()
        self.assertEqual(headers["Signature"], base64.b64encode(signature).decode())

    def test_signed_create_and_scope(self):
        raw = json.dumps({"name": "测试 品牌", "settings": SETTINGS}, ensure_ascii=False, indent=2).encode()
        self.respond(201, {"id": "12", "name": "测试 品牌"})
        response = self.client.post(PATH, params={"subAccountId": " 子账号 "}, content=raw,
                                    headers={"Content-Type": "application/json"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["Data"]["id"], "12")
        self.assertEqual(self.upstream.call_args.kwargs["params"], {"subAccountId": "子账号"})
        self.check_signature("POST", PATH, raw, "子账号")

    def test_default_scope_uses_only_the_signing_account(self):
        self.respond(200, [])
        for query in ("", "?mainAccountId=tester&subAccountId=", "?subAccountId=%20"):
            response = self.client.get(PATH + query)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.upstream.call_args.kwargs["params"], {})
            self.check_signature("GET", PATH)

    def test_switch_sub_account_per_request(self):
        self.respond(200)
        for method, suffix, sub in [
            ("GET", "", "shop-A"), ("GET", "/42", "shop-B"),
            ("DELETE", "/42", "shop-A"), ("GET", "", "店铺 100+"), ("GET", "", ""),
        ]:
            response = self.client.request(method, PATH + suffix, params={"subAccountId": sub})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.upstream.call_args.kwargs["params"], {"subAccountId": sub} if sub else {})
            self.check_signature(method, PATH + suffix, sub=sub)

    def test_plugin_path_signs_the_canonical_api_path(self):
        self.respond(200)
        for method, suffix in [("GET", ""), ("POST", ""), ("GET", "/7"), ("DELETE", "/7")]:
            response = self.client.request(method, "/api/editor/subaccounts/shop-7/templates/watermark" + suffix)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.upstream.call_args.kwargs["params"], {"subAccountId": "shop-7"})
            self.check_signature(method, PATH + suffix, sub="shop-7")

    def test_signed_request_cannot_switch_main_account(self):
        headers = {"AccountId": "other", "Timestamp": "1000000000", "Signature": "example"}
        self.assertEqual(self.client.get(PATH, headers=headers).status_code, 401)
        headers["AccountId"] = "tester"
        self.assertEqual(self.client.get(PATH + "?mainAccountId=other", headers=headers).status_code, 401)
        self.upstream.assert_not_called()

    def test_list_detail_delete_and_errors(self):
        for method, suffix, code in [
            ("GET", "", 200), ("GET", "/42", 200), ("DELETE", "/42", 200),
            ("GET", "", 401), ("GET", "/42", 404), ("POST", "", 409), ("GET", "", 503),
        ]:
            with self.subTest(method=method, suffix=suffix, code=code):
                self.respond(code)
                response = self.client.request(method, PATH + suffix)
                self.assertEqual(response.status_code, code)
                self.assertEqual(response.json(), self.upstream.return_value.json())
                self.assertEqual(response.headers["cache-control"], "no-store")
                self.assertEqual(self.upstream.call_args.kwargs["params"], {})
                self.check_signature(method, PATH + suffix)

    def test_reject_unauthorized_or_large_requests_locally(self):
        self.assertEqual(self.client.get(PATH + "?mainAccountId=other").status_code, 401)
        self.assertEqual(self.client.get(PATH + "?subAccountId=A&subAccountId=B").status_code, 400)
        self.assertEqual(self.client.get(PATH, params={"subAccountId": "x" * 101}).status_code, 400)
        self.assertEqual(self.client.get("/api/editor/subaccounts/A/templates/watermark?subAccountId=B").status_code, 400)
        self.assertEqual(self.client.get(PATH, headers={"Signature": "partial"}).status_code, 401)
        self.assertEqual(self.client.post(PATH, content=b"x" * 256001).status_code, 413)
        self.assertEqual(self.client.delete(PATH + "/0").status_code, 400)
        with patch.object(editor_templates.pictech_client, "secret_key", ""):
            self.assertEqual(self.client.get(PATH).status_code, 503)
        self.upstream.assert_not_called()

    def test_forward_existing_credentials_without_resigning(self):
        self.respond(403)
        credentials = {"AccountId": "tester", "Timestamp": "1000000000", "Signature": "example"}
        response = self.client.get(PATH + "?subAccountId=other", headers=credentials)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.upstream.call_args.kwargs["params"], {"subAccountId": "other"})
        for k, value in credentials.items():
            self.assertEqual(self.upstream.call_args.kwargs["headers"][k], value)

    def test_network_and_non_json_errors(self):
        self.respond(200)
        self.upstream.return_value._content = b"<html>not a template API</html>"
        self.assertEqual(self.client.get(PATH).status_code, 502)
        self.upstream.side_effect = requests.Timeout()
        self.assertEqual(self.client.get(PATH).status_code, 503)

    def demo_client(self):
        local = FastAPI()
        local.include_router(demo_templates.router, prefix="/api/editor/templates")
        local.include_router(demo_templates.router, prefix="/api/editor/subaccounts/{subAccountId}/templates")
        return TestClient(local)

    def test_local_demo_lifecycle(self):
        with self.demo_client() as client:
            check_templates(client)
            check_templates(client, sub_account_id="店铺 1")
            self.assertEqual(client.get(PATH).json()["Data"], [])
        self.upstream.assert_not_called()

    def test_demo_sub_account_isolation(self):
        with self.demo_client() as client:
            data = {"name": "同名水印", "settings": SETTINGS}
            a = client.post(PATH + "?subAccountId=A", json=data).json()["Data"]
            b = client.post("/api/editor/subaccounts/B/templates/watermark", json=data).json()["Data"]
            self.assertEqual(client.get(PATH + "?subAccountId=A").json()["Data"], [a])
            self.assertEqual(client.get(PATH + "?subAccountId=B").json()["Data"], [b])
            self.assertEqual(client.get(PATH).json()["Data"], [])
            path_a = PATH + "/" + a["id"]
            self.assertEqual(client.get(path_a + "?subAccountId=B").status_code, 404)
            self.assertEqual(client.delete(path_a + "?subAccountId=B").status_code, 404)
            self.assertEqual(client.get(path_a + "?subAccountId=A").json()["Data"]["settings"], SETTINGS)
            self.assertEqual(client.delete(path_a + "?subAccountId=A").status_code, 200)
            self.assertEqual(client.delete(PATH + "/" + b["id"] + "?subAccountId=B").status_code, 200)
