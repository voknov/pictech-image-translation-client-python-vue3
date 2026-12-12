# 用自己的数据库保存水印模板

适用于 `vue-pic-tech-editor@2.0.8`。客户后端实现下列四个接口后，编辑器里的「保存模板」「我的模板」和「管理」就能读写客户的表。模板请求可以全程留在客户系统内，沿用已有登录鉴权，无需 PicTech 密钥或额外的模板令牌。图片翻译、云端擦除仍按原方式配置。

| 交付文件 | 用途 |
| --- | --- |
| [MySQL 8.0 建表脚本](editor_annotation_template.mysql.sql) | 新建参考表，每个字段都有注释。已有业务表可按本文映射字段 |
| [OpenAPI 3.0.3 接口规范](watermark-templates.openapi.yaml) | 导入 Apifox、Postman 或 Swagger 工具，设置客户服务地址和登录凭据后调试。包含文字和图片水印示例 |

## 1. 接到自己的后端

1. 在客户数据库执行建表脚本，或复用已有业务表。实现下表中的四个操作。
2. 在 Vue 项目注册插件时，把 `apiConfig.ANNOTATION_TEMPLATES_API` 设置为客户路由前缀。下文使用 `/api/editor/templates`。如果原示例的 FastAPI 代理已占用这个地址，可改用 `/api/my-editor/templates` 并同步调整后端路由。
3. 将该前缀的请求转发到客户服务。用浏览器的网络面板确认列表和保存请求确实到达客户服务。如果沿用示例域名和路径，应替换原模板路由或调整网关转发。**只执行建表脚本不会改变示例的存储方式。**

```js
// 合并到原有 apiConfig，保留翻译、擦除等配置
app.use(ImageEditorPlugin, {
  apiConfig: {
    ...userApiConfig,
    ANNOTATION_TEMPLATES_API: '/api/editor/templates',
  },
})
```

插件自动追加 `/watermark` 和可选的 `/{id}`。前缀中请勿提前加入 `/watermark`、模板 ID 或查询串。插件使用 `credentials: 'same-origin'`，推荐由同源网关复用既有登录会话。OpenAPI 中的 `session` 是示例 Cookie 名，可改成实际名称。如果内部 API 需要自定义鉴权头，可由同源业务后端验证会话后再转发。

### 主账号和子账号如何确定

四个接口共用同一套规则，先验证身份和账号权限，再访问数据库。

- **主账号**由服务端从登录态确定，例如 `merchant-1`。客户自有系统可用自己的商户或用户 ID。如果复用示例的 PicTech 签名账号，可在服务端使用 `PICOTECH_API_KEY` 对应的账号。浏览器不能通过提交 `mainAccountId` 切换主账号。
- **子账号**在每次请求中确定。可以从已授权的当前登录上下文取得，或由业务接口传入 `subAccountId` 并由服务端核验归属。主、子账号 ID 均为去除首尾空白后最多 100 个字符的字符串。
- **默认规则**为 `subId = trim(subAccountId 或空串) 或 mainId`。未指定子账号、空串或纯空白时，子账号与主账号相同。此时也要校验主账号访问权限。列表、详情和删除都使用相同规则，不合并其他子账号的记录。
- **模板类型**从路由取固定值 `watermark`。2.0.8 标尺面板不使用模板，无需实现标尺接口。请求体只提交 `name` 和 `settings`。

| 当前主账号 | 本次有效子账号参数 | 写入和查询的 `(main_account_id, sub_account_id)` |
| --- | --- | --- |
| `merchant-1` | 省略或空白 | `('merchant-1', 'merchant-1')` |
| `merchant-1` | `shop-A` | `('merchant-1', 'shop-A')` |
| `merchant-1` | `shop-B` | `('merchant-1', 'shop-B')` |

**显式传递子账号时**，业务调用方可以请求 `GET /api/editor/templates/watermark/42?subAccountId=shop-A`。POST、列表和 DELETE 也使用同一个查询参数。插件只拼接路径，若沿用示例页的子账号切换方式，可配置以下前缀。

```js
const prefix = subAccountId
  ? '/api/editor/subaccounts/' + encodeURIComponent(subAccountId) + '/templates'
  : '/api/editor/templates'
// 将 prefix 赋给 apiConfig.ANNOTATION_TEMPLATES_API
```

例如，网关将 `/api/editor/subaccounts/shop-A/templates/watermark/42` 转给 `/api/editor/templates/watermark/42?subAccountId=shop-A`，保留方法、请求体与登录上下文。也可以在后端将两条路径映射到同一处理函数。拒绝重复传参或同时从路径和查询串传入子账号。示例页在初始化时读取账号，切换时应重新初始化对应的接口前缀和模板列表。

## 2. 四个接口

| 用户动作 | 方法 | 路径 | 成功返回 |
| --- | --- | --- | --- |
| 打开水印面板 | GET | `/api/editor/templates/watermark` | 200，模板摘要数组 |
| 点击「保存模板」 | POST | `/api/editor/templates/watermark` | 201，新模板摘要 |
| 点击模板应用到图片 | GET | `/api/editor/templates/watermark/{id}` | 200，摘要及完整设置 |
| 在「管理」中确认删除 | DELETE | `/api/editor/templates/watermark/{id}` | 200，删除成功消息 |

请求和响应使用 UTF-8 JSON。响应设置 `Content-Type: application/json` 和 `Cache-Control: no-store`。字段大小写必须一致。`Code` 是与 HTTP 状态码一致的数字，`Message` 是可直接显示的提示，`Data` 的结构由操作决定。若业务系统统一使用 `code/message/data`，请在接口出口转换为 `Code/Message/Data`。

### 新建模板

`POST /api/editor/templates/watermark`，请求体最多 **256000 字节**。界面未填写名称时，插件会生成名称后再提交。每次保存创建一条新记录，画布上的拖动或文字编辑不会自动覆盖旧模板。

```json
{
  "name": "店铺右下角",
  "settings": {
    "type": "text",
    "text": "我的品牌",
    "image": "",
    "color": "#FFFFFF",
    "opacity": 65,
    "size": 18,
    "rotation": 0,
    "placement": "bottom-right",
    "position": { "xEdge": "right", "xRatio": 0.15, "yEdge": "bottom", "yRatio": 0.1 }
  }
}
```

保存成功后返回 HTTP 201。`id` 始终返回十进制字符串，避免 JavaScript 处理大整数时精度丢失。`updatedAt` 由服务端生成，单位为毫秒。

```json
{"Code":201,"Message":"模板已保存","Data":{"id":"42","name":"店铺右下角","updatedAt":1797062400000}}
```

### 列表

`GET /api/editor/templates/watermark` 返回当前账号范围的全部摘要，按更新时间和数值 ID 倒序排列。列表不加载图片或 `settings`。空列表返回 `{"Code":200,"Message":"success","Data":[]}`，插件直接读取数组。

```json
{"Code":200,"Message":"success","Data":[{"id":"42","name":"店铺右下角","updatedAt":1797062400000}]}
```

### 详情

`GET /api/editor/templates/watermark/42` 返回 HTTP 200。**`Data.settings` 必须是 JSON 对象。** 如果表中保存的是字符串，返回前须反序列化一次，保留图片和位置的原始值。

```json
{
  "Code": 200,
  "Message": "success",
  "Data": {
    "id": "42",
    "name": "店铺右下角",
    "updatedAt": 1797062400000,
    "settings": {
      "type": "text", "text": "我的品牌", "image": "",
      "color": "#FFFFFF", "opacity": 65, "size": 18, "rotation": 0,
      "placement": "bottom-right",
      "position": { "xEdge": "right", "xRatio": 0.15, "yEdge": "bottom", "yRatio": 0.1 }
    }
  }
}
```

### 删除

`DELETE /api/editor/templates/watermark/42` 成功后返回 HTTP 200 和以下 JSON。插件会解析响应体，请勿返回空的 204。删除模板不影响已添加到图片上的水印。

```json
{"Code":200,"Message":"模板已删除"}
```

### 错误处理

| HTTP 与 `Code` | 处理规则 |
| --- | --- |
| 400 | JSON、名称、模板字段、ID 或子账号参数不合法 |
| 401 | 未登录或会话失效 |
| 403 | 当前用户没有请求的主账号或子账号权限 |
| 404 | 已授权账号范围内找不到该模板，包括已删除或传入其他账号的模板 ID |
| 409 | 同一主账号、子账号、类型下名称重复。保留原记录，提示改名 |
| 413 | 请求体超过 256000 字节 |
| 503 | 模板存储服务暂不可用 |

```json
{"Code":409,"Message":"已有同名模板，请换一个名称"}
```

## 3. 保存哪些字段

`name` 去除首尾空白后为 1 至 60 个字符。`settings` 只保存一层水印，原图、编辑画布 `TemplateJson`、标尺和图片翻译结果都不写入模板表。除 `position` 外，下表各字段必填。

| `settings` 字段 | 类型与约束 |
| --- | --- |
| `type` | `text` 文字或 `image` 图片 |
| `text` | 文字模式去除首尾空白后为 1 至 100 个字符，图片模式传 `""` |
| `image` | 文字模式传 `""`。图片模式为完整的 `data:image/png;base64,...`，含前缀不超过 250000 个字符。服务端校验 Base64、PNG 内容及宽高均不超过 512 像素 |
| `color` | 六位十六进制颜色，形如 `#FFFFFF` |
| `opacity` | 不透明度百分比，整数 5 至 100 |
| `size` | 相对图片短边的大小百分比，整数 5 至 90 |
| `rotation` | 旋转角度，整数 -180 至 180 |
| `placement` | `center`、`top-left`、`top-right`、`bottom-left`、`bottom-right` 或 `tile` |
| `position` | 可选对象，保存水印中心距最近两条边的比例。平铺 `tile` 时必须省略。缺省时插件按 `placement` 放置 |

`position` 存在时必须同时保留 `xEdge`（`left` 或 `right`）、`yEdge`（`top` 或 `bottom`）、`xRatio` 和 `yRatio`。两个比例是 0 至 0.5 的数值，允许 0 和小数。请勿转成像素、百分数字符串或整数。上例套用到宽 800、高 1200 的图时，中心距右边 120 像素、下边 120 像素。插件负责换算，后端只需完整读写设置。

## 4. 数据表与读写示例

[建表脚本](editor_annotation_template.mysql.sql) 适用于 MySQL 8.0。已有同名表时 `CREATE TABLE IF NOT EXISTS` 会跳过创建，需自行核对列和索引。客户可改用自己的表名或原生 JSON 列，只要按下面的字段关系读写即可。

| 参考列 | 数据来源和接口映射 |
| --- | --- |
| `id` | 自增主键，转成 `Data.id` 字符串返回 |
| `main_account_id`、`sub_account_id` | 服务端确定的账号范围，四个操作都必须使用 |
| `kind` | 服务端固定为 `watermark` |
| `name` | 去除首尾空白后的 `name`。参考表使用 `utf8mb4_bin`，名称区分大小写 |
| `settings` | 将请求中的 `settings` 对象单独序列化一次，详情还原为对象。图片数据可能超过普通 TEXT 容量，参考表使用 MEDIUMTEXT |
| `updated_at` | 保存时的 Unix 毫秒时间戳，响应中的 `updatedAt` 为数字 |

以下 `:参数名` 表示驱动绑定参数，请按所用数据库驱动替换。`:mainId` 和 `:subId` 来自已授权的账号上下文。`:id` 应校验为正整数，并在数据库主键范围内。

```sql
-- 新建。提交成功后使用本次插入返回的主键生成摘要。
INSERT INTO editor_annotation_template
    (main_account_id, sub_account_id, kind, name, settings, updated_at)
VALUES
    (:mainId, :subId, 'watermark', :name, :settingsJson, :updatedAt);

-- 列表。相同毫秒内保存的模板按数值主键倒序排列。
SELECT id, name, updated_at
FROM editor_annotation_template
WHERE main_account_id = :mainId AND sub_account_id = :subId AND kind = 'watermark'
ORDER BY updated_at DESC, id DESC;

-- 详情。未命中返回 404。
SELECT id, name, settings, updated_at
FROM editor_annotation_template
WHERE main_account_id = :mainId AND sub_account_id = :subId AND kind = 'watermark' AND id = :id;

-- 删除。影响一行且事务提交成功后返回 200，影响零行返回 404。
DELETE FROM editor_annotation_template
WHERE main_account_id = :mainId AND sub_account_id = :subId AND kind = 'watermark' AND id = :id;
```

由联合唯一索引 `uk_account_kind_name` 保证并发同名保存只有一次成功。将该索引的重复键错误映射为 409，避免使用覆盖写入。列表使用 `idx_account_kind_updated`。写操作失败时回滚事务，响应中不要包含数据库错误详情或凭据。

## 5. 联调验收

1. 用测试账号 `merchant-1 / shop-A` 保存上面的文字模板，记录返回的 `id`。验证列表包含该 ID，详情的 `settings` 与请求一致，重复创建同名模板返回 409。
2. 以有权访问的 `shop-B` 查询列表，确认没有 A 的记录。用 B 读取或删除 A 的 ID 都应返回 404。B 可以保存同名模板。换另一个主账号、沿用相同子账号 ID 再验证一次隔离。
3. 在主账号有权限的会话中，分别省略子账号、传空白和显式传入主账号 ID，三次查询应命中同一组模板。对无主账号权限的用户验证回退请求被拒绝。
4. 刷新页面并重启客户服务，确认模板仍存在。换图应用模板，检查边距。用 OpenAPI 中的图片示例验证 PNG 能完整保存、平铺模板没有 `position`。
5. 用 A 删除自己的模板，再次读取应返回 404，B 的同名模板仍存在。最后清理本次创建的测试记录。
