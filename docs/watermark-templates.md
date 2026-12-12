# 2.0.8 水印模板接口

[返回运行指南](../README.md)

浏览器调用当前站点的 FastAPI，FastAPI 使用图片翻译的 PicTech API 凭据签名。模板不需要另设令牌，也不要求浏览器保存账号和密钥。使用 PicTech 托管服务时，接入方无需创建模板表。

## 插件配置

在已有的 `apiConfig` 中增加以下配置。完整示例见 [main.js](../frontend/src/main.js)。

```js
app.use(ImageEditorPlugin, {
  apiConfig: {
    ANNOTATION_TEMPLATES_API: '/api/editor/templates',
  },
})
```

`buttonConfig.watermark` 和 `buttonConfig.dimension` 控制侧边栏入口。插件会自动追加 `/watermark` 和模板 ID。2.0.8 仅水印使用模板。真实模式的代理兼容 `dimension` 类型，标尺面板不加载模板。

## 接口约定

所有路径相对于 FastAPI 地址。响应为 JSON，带 `Cache-Control: no-store`。成功时按 HTTP 状态码返回数字 `Code`、提示 `Message` 和可选的 `Data`。

| 操作 | 方法 | 路径 | 成功响应 |
| --- | --- | --- | --- |
| 列表 | GET | `/api/editor/templates/watermark` | 200，`Data` 为摘要数组，最新在前 |
| 新建 | POST | `/api/editor/templates/watermark` | 201，`Data` 为新模板摘要 |
| 详情 | GET | `/api/editor/templates/watermark/{id}` | 200，`Data` 为摘要加 `settings` |
| 删除 | DELETE | `/api/editor/templates/watermark/{id}` | 200，只删除对应模板 |

模板摘要包含字符串 `id`、名称 `name` 和毫秒时间戳 `updatedAt`。同一主账号、子账号和模板类型下名称唯一。编辑画布上的水印不会自动覆盖旧模板。删除模板也不会删除已经放入画布的水印。

### 用命令行试一次

启动 `python run.py --demo` 后，可以执行以下命令。Windows 用户也可以直接运行 [check_templates.py](../check_templates.py)。

```bash
curl -i http://127.0.0.1:8000/api/editor/templates/watermark
curl -i -X POST http://127.0.0.1:8000/api/editor/templates/watermark \
  -H 'Content-Type: application/json' \
  --data-binary '{
    "name": "店铺右下角",
    "settings": {
      "type": "text", "text": "我的品牌", "image": "",
      "color": "#FFFFFF", "opacity": 65, "size": 18,
      "rotation": 0, "placement": "bottom-right",
      "position": {"xEdge":"right","xRatio":0.15,"yEdge":"bottom","yRatio":0.1}
    }
  }'
```

创建成功时的响应示例

```json
{"Code":201,"Message":"模板已保存","Data":{"id":"42","name":"店铺右下角","updatedAt":1797062400000}}
```

将下面的 `42` 替换为本次新建返回的 `Data.id`。第二条命令会删除对应模板。

```bash
curl -i http://127.0.0.1:8000/api/editor/templates/watermark/42
curl -i -X DELETE http://127.0.0.1:8000/api/editor/templates/watermark/42
```

## 水印设置

真实服务限制请求体不超过 256000 字节。模板名称去除首尾空白后长度为 1 到 60 个字符。`settings` 保存一层水印，不包含原图、标尺和整张画布的 `TemplateJson`。本地演示简化了字段校验，完整约束以真实接口为准。

| 字段 | 说明 |
| --- | --- |
| `type` | 文字用 `text`，图片用 `image` |
| `text` | 文字水印为 1 到 100 个字符，图片水印填空字符串 |
| `image` | 文字水印填空字符串，图片用 `data:image/png;base64,...`，最长边不超过 512 像素，整个字符串最多 250000 个字符 |
| `color` | 六位 HEX 颜色，如 `#FFFFFF` |
| `opacity` | 不透明度，5 到 100 的整数 |
| `size` | 相对图片短边的大小百分比，5 到 90 的整数 |
| `rotation` | 旋转角度，-180 到 180 的整数 |
| `placement` | `center`、`top-left`、`top-right`、`bottom-left`、`bottom-right`、`tile` |
| `position` | 可选。保存水印中心到最近边的比例。平铺时省略此字段 |

`xEdge` 取 `left` 或 `right`，`yEdge` 取 `top` 或 `bottom`。`xRatio`、`yRatio` 均在 0 到 0.5 之间。示例位置表示中心距右边 15% 图宽、距下边 10% 图高。换成 800 × 1200 的图片时，水印中心距离右边 120 像素、下边 120 像素。

## 账号范围

普通插件调用只传模板内容。这个示例是单账号应用，所有能访问它的浏览器共用所配置的账号范围。

- `PICOTECH_API_KEY` 对应签名用的 `AccountId`。
- `PICOTECH_MAIN_ACCOUNT_ID` 选填，对应 `mainAccountId`。留空时使用已验签的 `AccountId`。显式指定时只能使用该 API 账号或它关联的用户 ID。
- `PICOTECH_SUB_ACCOUNT_ID` 选填，对应 `subAccountId`。留空时沿用主账号。新增、列表、详情和删除使用相同的主子账号组合。
- 浏览器不能通过改查询参数要求示例后端为其他账号签名。多人系统应将 [路由中的固定范围](../backend/app/routers/editor_templates.py) 替换为根据宿主登录态和权限核验得到的账号范围。

## 服务端签名

使用示例后端时，签名由 [PicTechApiClient.request_editor_template](../backend/app/clients/pictech_api_client.py) 自动生成。其他可信后端也可以提供完整的 `AccountId`、`Timestamp` 和 `Signature` 请求头，代理会将签名和主子账号参数原样交由 PicTech 验证，缺少部分签名头会返回 401。

1. 取大写 HTTP 方法、内部路径、去除首尾空白后的 `mainAccountId` 和 `subAccountId`、原始请求体的 SHA-256 小写十六进制摘要。内部路径包含模板 ID，排除网关前缀和查询串。未传的账号字段用空字符串。GET、DELETE 对空字节计算摘要。
2. 将这五个值按顺序组成数组，使用 UTF-8 紧凑 JSON 编码，保留中文字符，分隔符不含空格。对结果计算 SHA-256 小写十六进制摘要，得到 `TemplateRequest`。
3. 按翻译接口的规则拼接 `AccountId={账号}&TemplateRequest={摘要}&Timestamp={秒级时间戳}&SecretKey={密钥}`。以同一密钥对 UTF-8 字节计算 HMAC-SHA256，然后 Base64 编码为 `Signature`。
4. 发送三个签名请求头。POST 发送参与签名的同一份原始字节。不要把密钥或签名原文写入浏览器、日志和分享包。

## 常见错误

| 状态 | 检查项 |
| --- | --- |
| 400 / 422 | 检查模板字段、名称、类型和资源 ID |
| 401 | 检查账号密钥、签名头、主子账号范围、请求体原始字节和机器时钟。PicTech 验签允许 300 秒时差 |
| 403 | 主账号与当前 API 账号不匹配 |
| 404 | 确认请求路径和账号范围，核实模板是否已删除 |
| 409 | 已存在同名模板，换一个名称 |
| 413 | 请求体过大，缩小 Logo 后重试 |
| 502 | 上游未返回预期 JSON，检查网关前缀与代理路径 |
| 503 | 检查 `backend/.env` 是否生效、后端是否已重启，以及模板服务是否可达 |

如果浏览器收到 HTML 或本地 404，检查是否启动了本项目的 FastAPI，开发服务器是否代理 `/api`，以及注册插件时是否重复拼接了 `/watermark`。
