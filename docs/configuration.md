# 用自己的图片和账号接入编辑器

本指南适用于 `vue-pic-tech-editor@2.0.8` 的 Vue 3 + FastAPI 示例。首次安装依赖请看 [README 的启动步骤](../README.md#1-启动本地演示)。以下路径均相对包含 `run.py` 的项目根目录。

## 1. 先决定用户打开页面后看到什么

| 目标 | 前端配置 | 后端启动 | 打开首页后 |
| --- | --- | --- | --- |
| 先用两张样图试用 | 标准包保留 `"showDemoImages": "auto"` | `python run.py --demo` | 默认选中横图，可以切换竖图 |
| 用自己的文件测试水印、标尺、裁剪 | `"showDemoImages": false` | `python run.py --demo` | 点「打开本地图片」，可一次选多张 |
| 给用户上传图片并翻译 | 保留 `"auto"` 或改为 `false` | 配置账号后执行 `python run.py` | 点「上传图片」，选择语言后翻译，完成后进入编辑器 |
| 直接编辑本机文件，使用云端水印模板 | 使用下方「只显示编辑器」配置 | 配置账号后执行 `python run.py` | 选图时跳过翻译，打开水印时使用当前账号的模板 |

### 改哪个文件

| 使用方式 | 修改位置 | 何时生效 |
| --- | --- | --- |
| 解压分享包，用 FastAPI 提供页面 | `frontend/dist/editor-config.json` | 保存后刷新页面，无需 Node.js |
| 使用 `npm run serve` 开发 | [frontend/public/editor-config.json](../frontend/public/editor-config.json) | 保存后刷新开发页 |
| 从源码构建部署包 | [frontend/public/editor-config.json](../frontend/public/editor-config.json) | 在 `frontend` 目录运行 `npm run build`，部署新 `dist` |

每次构建都会用 `public` 的配置覆盖 `dist` 中的文件。长期保留改动请修改 `public`。浏览器可以直接读取 [运行中的前端配置](http://127.0.0.1:8000/editor-config.json)，这里仅放界面开关。**账号密钥只放在后端。**

### 去掉横图和竖图，保留自己的图片记录

将配置文件内容改为以下 JSON。布尔值 `false` 和 `true` 不加引号，文件中不能有注释或末尾多余的逗号。

```json
{
  "showDemoImages": false,
  "showSidebar": true,
  "buttonConfig": {}
}
```

刷新后，首页不加载 `landscape.png` 和 `portrait.png`，试用步骤也会消失。第一张图片加载后，侧栏出现「图片记录」。该列表只保留在当前页面，刷新会清空。

- `showDemoImages` 支持 `"auto"`、`true`、`false`。标准包在本地演示时默认展示样图。设为 `true` 可在真实接口模式使用样图测试模板，无需先提交翻译。
- `showSidebar` 控制示例外层的品牌、图片列表和运行状态。关闭后仍可使用编辑器内部的水印、标尺和裁剪工具，页面不提供历史图片切换入口。
- 关闭展示后，标准包里仍有静态文件。交付时若要求不包含任何示例图片，运行 `python package_demo.py --without-demo-images`，分发 `releases/` 中的 `-no-samples.zip`。这个包不含两张样图和文档截图，重新构建也不会恢复样图。若需恢复，先从标准包复制两张 PNG 到 `frontend/public/`，恢复 `"auto"` 后重新构建。

### 只显示编辑器，打开本地图片直接编辑

```json
{
  "showDemoImages": false,
  "showSidebar": false,
  "buttonConfig": {
    "upload": false,
    "erase": false,
    "save": false
  }
}
```

这里关闭了翻译上传、云端擦除和模拟保存。用户仍能使用水印、标尺、裁剪和导出。只想隐藏侧栏并保留翻译时，把 `buttonConfig` 改为 `{}`，配置好后端账号并启动真实模式。

`buttonConfig` 只需填写想关闭的项目。未列出的按钮默认开启。空画布有翻译入口时只显示「上传图片」，载入图片后再显示编辑工具。本地演示和后端未配置凭据时，翻译上传与云端擦除始终关闭。

| 功能 | 对应配置项 |
| --- | --- |
| 翻译上传、云端擦除 | `upload`、`erase` |
| 添加文本、局部恢复、裁剪 | `addText`、`restore`、`crop` |
| 水印、标尺 | `watermark`、`dimension` |
| 撤销、重做、复原 | `undo`、`redo`、`reset` |
| 导出、保存画布、对照原图 | `export`、`save`、`compare` |

## 2. 配置后端和账号

本地试用只需 `python run.py --demo`，无需填写任何密钥。要使用真实接口，首次配置时复制 [backend/.env.example](../backend/.env.example) 为 `backend/.env`。若文件已存在，请直接编辑以保留已有设置。

```dotenv
PICOTECH_BASE_URL=https://pictech.top/pictech/commonapi
PICOTECH_API_KEY=你的AccountId
PICOTECH_SECRET=你的SecretKey
UPLOAD_DIR=uploads
```

| 字段 | 如何填写 |
| --- | --- |
| `PICOTECH_BASE_URL` | PicTech 上游网关前缀，保留 `/pictech/commonapi`，客户端会追加业务路径 |
| `PICOTECH_API_KEY` | 签名账号，同时作为模板主账号，翻译、擦除和模板共用 |
| `PICOTECH_SECRET` | 与账号配对的签名密钥，后端用它生成签名 |
| `UPLOAD_DIR` | 导出和编辑中间文件的可写目录，相对路径以启动目录为准。默认从项目根目录启动时写入 `uploads/` |

系统环境变量优先于 `backend/.env`。修改后停掉原进程，执行 `python run.py`，打开 [状态接口](http://127.0.0.1:8000/api/demo/status)。看到 `{"mode":"pictech","configured":true}` 表示已读取非空配置。验证密钥是否有效，可在标准包暂时启用样图，打开「水印」检查模板列表请求。提交翻译或擦除任务可能产生费用。

### 每次请求传入子账号

示例可同时打开 [shop-A](http://127.0.0.1:8000/?subAccountId=shop-A) 和 [shop-B](http://127.0.0.1:8000/?subAccountId=shop-B)。[frontend/src/main.js](../frontend/src/main.js) 在页面初始化时读取子账号，插件访问 `/api/editor/subaccounts/shop-A/templates/watermark`。切换账号时，使用新 URL 重新载入页面。

业务后端也可以直接请求 `GET /api/editor/templates/watermark?subAccountId=shop-A`。新增、查询和删除都在各自请求里传入当前用户的子账号，省略或留空时默认使用主账号。无需在环境变量中固定子账号。参见[水印模板接口与签名](watermark-templates.md)。

## 3. 接入现有 Vue 页面

如业务系统已有图片地址，可直接传入编辑器，省去用户选图和提交翻译的步骤。按 [main.js](../frontend/src/main.js) 注册插件、样式和 `apiConfig` 后，在已有页面中使用下方组件。示例中的 `image` 由业务接口返回，最小数据为 `{ RequestId: 'product-42', Data: { SourceUrl: '/uploads/product-42.jpg' } }`。请换为自己的唯一 ID 和可访问的图片地址。

```vue
<template>
  <div v-if="current" style="height: 100vh">
    <ImageEditor
      :key="current.RequestId"
      :initial-data="current"
      @new-result="current = $event"
      @save-result="emit('saved', $event)"
    />
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({ image: Object })
const emit = defineEmits(['saved'])
const current = ref(null)
watch(() => props.image, image => { current.value = image }, { immediate: true })
</script>
```

- 图片地址可以使用同源地址。若使用独立图片域名，请允许编辑器所在站点跨域读取该图片，并实际验证画布导出。
- 若已有翻译结果，完整保留接口返回的 `Data`，以便加载文字图层和编辑记录。需要示例里的自定义裁剪比例时，使用 [ImageEditorWithCropRatios.vue](../frontend/src/ImageEditorWithCropRatios.vue) 包装组件。
- `editor-config.json` 由示例的 [App.vue](../frontend/src/App.vue) 读取。单独嵌入插件时，请通过 `button-config` 传入完整按钮配置，可参考 `App.vue` 中的 `defaultButtons`。

## 4. 前后台分开部署

- **同一进程试用**　构建好的前端由 [FastAPI](../backend/app/main.py) 在站点根目录提供。打开 [首页](http://127.0.0.1:8000/) 即可。请通过 HTTP 访问，避免直接双击 `index.html`。
- **前端独立开发**　在根目录启动后端，另开终端进入 `frontend` 执行 `npm run serve`。访问 [开发页](http://localhost:8080/)。若后端地址变更，在 [vue.config.js](../frontend/vue.config.js) 同时修改 `/api` 和 `/uploads` 的 `target`，然后重启前端开发服务。
- **独立静态站点**　将 `frontend/dist/` 内容部署到站点根目录，保留 `/editor-config.json`。由网关将 `/api/` 和 `/uploads/` 连同原路径转发到自己的 FastAPI 服务。开发代理只在 `npm run serve` 时生效。浏览器不应直连需签名的上游接口。

### 多人使用前需要完成的工作

1. **补齐登录和授权。** 示例仅监听本机，没有用户登录系统。接入宿主登录态后，对翻译、擦除、保存和文件访问做权限校验。在 [resolve_sub_account](../backend/app/routers/editor_templates.py) 中核验子账号归属，并限制省略子账号时的主账号权限。隐藏按钮不会限制接口访问。
2. **实现画布持久化。** [`/api/translate/save`](../backend/app/routers/translate.py) 当前模拟成功。需要跨页面恢复编辑时，将画布数据按用户和图片 ID 保存到业务存储，重新打开时读回。浏览器本地选图生成的 `blob:` 地址仅在当前页面有效，持久化前先将原图存入自己的文件服务。水印模板使用独立接口。
3. **管理文件访问。** 示例将 `UPLOAD_DIR` 挂载到 `/uploads/`。部署前按业务需求控制文件访问和清理周期，避免将用户图片或 `backend/.env` 放入公开发布包。

返回 [README](../README.md) 查看安装、构建和测试命令。
