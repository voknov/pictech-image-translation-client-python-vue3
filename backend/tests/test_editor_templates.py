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

from backend.app import config
from backend.app.main import app
from backend.app.routers import demo_templates, editor_templates
from check_templates import PATH, SETTINGS, check_templates


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        for method in (
            patch.multiple(editor_templates.pictech_client, base_url="https://example.invalid/gateway/",
                           api_key="tester", secret_key="test-secret"),
            patch.multiple(config, PICOTECH_MAIN_ACCOUNT_ID="", PICOTECH_SUB_ACCOUNT_ID=""),
        ):
            method.start()
            self.addCleanup(method.stop)
        mock = patch("backend.app.clients.pictech_api_client.requests.request")
        self.upstream = mock.start()
        self.addCleanup(mock.stop)

    def respond(self, code, data=None):
        response = requests.Response()
        response.status_code = code
        response._content = json.dumps({"Code": code, "Message": "测试响应", "Data": data}).encode()
        self.upstream.return_value = response

    def check_signature(self, method, path, raw=b"", main="", sub=""):
        args, kwargs = self.upstream.call_args
        self.assertEqual(args, (method, "https://example.invalid/gateway" + path))
        self.assertEqual(kwargs["data"] or b"", raw)
        self.assertFalse(kwargs["allow_redirects"])
        headers = kwargs["headers"]
        self.assertEqual(headers["AccountId"], "tester")
        context = json.dumps([method, path, main, sub, hashlib.sha256(raw).hexdigest()],
                             ensure_ascii=False, separators=(",", ":")).encode()
        digest = hashlib.sha256(context).hexdigest()
        plain = f"AccountId=tester&TemplateRequest={digest}&Timestamp={headers['Timestamp']}&SecretKey=test-secret"
        signature = hmac.new(b"test-secret", plain.encode(), hashlib.sha256).digest()
        self.assertEqual(headers["Signature"], base64.b64encode(signature).decode())

    def test_signed_create_and_scope(self):
        raw = json.dumps({"name": "测试 品牌", "settings": SETTINGS}, ensure_ascii=False, indent=2).encode()
        self.respond(201, {"id": "12", "name": "测试 品牌"})
        with patch.multiple(config, PICOTECH_MAIN_ACCOUNT_ID="owner", PICOTECH_SUB_ACCOUNT_ID="子账号"):
            response = self.client.post(PATH, content=raw, headers={"Content-Type": "application/json"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["Data"]["id"], "12")
        self.assertEqual(self.upstream.call_args.kwargs["params"], {"mainAccountId": "owner", "subAccountId": "子账号"})
        self.check_signature("POST", PATH, raw, "owner", "子账号")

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
        self.assertEqual(self.client.get(PATH + "?subAccountId=other").status_code, 401)
        self.assertEqual(self.client.get(PATH, headers={"Signature": "partial"}).status_code, 401)
        self.assertEqual(self.client.post(PATH, content=b"x" * 256001).status_code, 413)
        self.assertEqual(self.client.delete(PATH + "/0").status_code, 400)
        with patch.object(editor_templates.pictech_client, "secret_key", ""):
            self.assertEqual(self.client.get(PATH).status_code, 503)
        self.upstream.assert_not_called()

    def test_forward_existing_credentials_without_resigning(self):
        self.respond(403)
        credentials = {"AccountId": "caller", "Timestamp": "1000000000", "Signature": "example"}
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

    def test_local_demo_lifecycle(self):
        local = FastAPI()
        local.include_router(demo_templates.router)
        with TestClient(local) as client:
            check_templates(client)
            self.assertEqual(client.get(PATH).json()["Data"], [])
        self.upstream.assert_not_called()
