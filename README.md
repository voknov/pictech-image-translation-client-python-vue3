# PicTech 图片翻译编辑器 2.0.8 · Python 后端版

这是一个可独立运行的图片翻译与编辑示例。前端使用 Vue 3.5、Vue CLI 5 和 `vue-pic-tech-editor@2.0.8`，后端使用 Python FastAPI。你可以先用自己的图片试用编辑器，再配置 PicTech 账号调用翻译、擦除和水印模板接口。

| 我想做什么 | 从这里开始 |
| --- | --- |
| 第一次使用，拿到的是 ZIP 分享包 | [安装 Python 依赖并启动](#安装后端依赖并启动)，包内已有编译好的前端 |
| 第一次使用，从 Git 获取源码 | [查看工程结构](#项目结构)，按[运行指南](#1-启动本地演示)构建前端并启动后端 |
| 使用自己的账号和图片 | [后端账号配置](#2-使用真实-pictech-接口) · [去掉示例图片](#如何去掉示例图片) · [配置工具按钮](#按钮配置) |
| 已接入旧版，升级到 2.0.8 | [旧版升级指南](#旧版升级指南) · [跨图验证水印模板](#用两张图验证-208) |
| 将水印模板保存到自己的数据库 | [客户自存接口规范](docs/self-hosted-templates.md) · [MySQL 建表脚本](docs/editor_annotation_template.mysql.sql) · [OpenAPI 文件](docs/watermark-templates.openapi.yaml) |
| 集成到自己的项目 | [插件注册与接口配置](#插件注册与接口配置) · [前后台配置指南](docs/configuration.md) · [水印模板接口](docs/watermark-templates.md) |

## 项目特点

- **图片翻译与编辑**　上传图片并选择语言，翻译完成后可编辑文字、恢复原图、局部恢复、擦除、裁剪、绘制标尺、添加水印、对照原图和导出。
- **水印模板**　可在一张图上保存水印，在另一张图上复用。真实模式按主账号和子账号区分模板。
- **前后端部署**　FastAPI 可以直接提供前端页面，也可以和 Vue 开发服务器分开运行。后端读取 `backend/.env`，负责请求签名、接口转发和文件管理。

### 如何选择运行模式

| 想做什么 | 启动命令 | 模板保存位置 |
| --- | --- | --- |
| 先试用编辑器，无需账号 | `python run.py --demo` | 本机 FastAPI 进程内存，重启清空 |
| 验证实际账号、图片翻译和擦除 | 配置 `backend/.env` 后运行 `python run.py` | PicTech 服务端，按主账号和子账号隔离 |

两种模式使用同一个本机端口。切换前先按 Ctrl+C 停掉原进程。可从侧栏或 [运行状态](http://127.0.0.1:8000/api/demo/status) 确认当前模式。

![在竖图上套用横图保存的水印](docs/demo.png)

## 项目结构

```text
pictech-image-translation-client-python-vue3/
├── backend/
│   ├── app/
│   │   ├── main.py                     FastAPI 入口、路由、跨域与静态文件
│   │   ├── config.py                   读取环境变量和 backend/.env
│   │   ├── routers/
│   │   │   ├── translate.py            翻译、查询、擦除、导出与模拟保存
│   │   │   ├── editor_templates.py     真实模板接口和账号范围校验
│   │   │   └── demo_templates.py       本地演示用的内存模板
│   │   ├── services/translation_service.py   翻译业务与文件存储
│   │   ├── clients/pictech_api_client.py     PicTech 请求签名与转发
│   │   └── models/translation_models.py      请求字段和数据校验
│   ├── tests/test_editor_templates.py  模板接口离线测试
│   ├── requirements.txt                运行依赖
│   ├── requirements-test.txt           测试依赖
│   ├── .env.example                    账号配置示例
│   └── .env                            本机凭据，自行创建，不随包分发
├── frontend/
│   ├── public/
│   │   ├── index.html                  页面入口
│   │   ├── editor-config.json          样图、外侧栏和按钮开关
│   │   └── landscape.png、portrait.png  标准版的横图和竖图
│   ├── src/
│   │   ├── main.js                     注册插件、样式与各接口地址
│   │   ├── App.vue                     图片列表、画布切换和事件处理
│   │   └── ImageEditorWithCropRatios.vue  自定义裁剪比例
│   ├── vue.config.js                   构建目录与开发代理
│   ├── package.json                    前端依赖和脚本
│   ├── package-lock.json               npm 依赖锁文件
│   └── dist/                           编译产物，分享包已包含
├── docs/                               前后台配置、模板接口文档、OpenAPI 和建表脚本
├── .venv/                              按下文创建的 Python 虚拟环境
├── uploads/                            启动时自动创建的默认文件目录
├── releases/                           打包后生成的 ZIP 所在目录
├── run.py                              统一启动入口
├── check_templates.py                  对运行中的服务测试模板接口
├── package_demo.py                     生成标准版或无样图版
└── README.md                           本文档
```

## 1. 启动本地演示

### 先决条件

从包含 `run.py` 的项目根目录开始。后端建议使用 Python 3.10 或更高版本和 pip。

- **解压分享包**　已有 `frontend/dist/index.html`，可以直接跳到[安装后端依赖并启动](#安装后端依赖并启动)，无需 Node.js。
- **使用源码**　建议使用 Node.js 22 和 npm 10。先完成下面的前端构建，再安装并启动后端。

### 从源码构建前端

[frontend/package.json](frontend/package.json) 使用 Vue 3.5.x、`@vue/compiler-sfc` 3.5.x 和 `vue-pic-tech-editor` 2.0.8。以下命令按锁文件安装依赖、检查版本并编译。如果列表中仍有 `vue-template-compiler`，请检查项目是否残留 Vue 2 的依赖。

```bash
cd frontend
npm ci --ignore-scripts
npm ls vue vue-pic-tech-editor @vue/compiler-sfc vue-template-compiler --depth=0
npm run build
cd ..
```

构建完成后检查 `frontend/dist/index.html` 和 `frontend/dist/editor-config.json`。FastAPI 启动时会挂载 `frontend/dist/`，在同一端口提供页面与接口。

### 安装后端依赖并启动

在项目根目录创建 Python 虚拟环境并安装 [backend/requirements.txt](backend/requirements.txt) 中的依赖。已有虚拟环境时可继续使用。

macOS 或 Linux 运行以下命令。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python run.py --demo
```

Windows PowerShell 可直接调用虚拟环境中的 Python。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe run.py --demo
```

### 访问应用

终端出现 `Application startup complete.` 后，打开 [编辑器](http://127.0.0.1:8000/) 或 [接口文档](http://127.0.0.1:8000/docs)。访问 [运行状态](http://127.0.0.1:8000/api/demo/status) 应看到 `{"mode":"demo","configured":false}`。本地演示无需账号。

标准版默认显示两张图片。无样图版可点「打开本地图片」选择自己的文件。演示模式隐藏上传翻译和云端擦除入口。水印模板刷新后仍可用，重启后端后清空。

## 2. 使用真实 PicTech 接口

### 后端配置

按上一节安装好依赖后，先按 Ctrl+C 停止本地演示。首次使用时，在项目根目录按系统选择下面一条命令，将 [backend/.env.example](backend/.env.example) 复制成 `backend/.env`。**已有配置时直接修改原文件，保留自己的密钥和上传目录。**

| 系统 | 首次创建配置文件 |
| --- | --- |
| macOS / Linux | `cp -n backend/.env.example backend/.env` |
| Windows PowerShell | `if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }` |

用文本编辑器打开 `backend/.env`，填写自己的凭据。

```dotenv
PICOTECH_BASE_URL=https://pictech.top/pictech/commonapi
PICOTECH_API_KEY=你的AccountId
PICOTECH_SECRET=你的SecretKey
UPLOAD_DIR=uploads
```

| 变量 | 用途 |
| --- | --- |
| `PICOTECH_BASE_URL` | 上游 API 网关地址。保留 `/pictech/commonapi`，客户端会追加业务路径 |
| `PICOTECH_API_KEY` | PicTech 的 AccountId，同时用作签名账号和模板主账号 |
| `PICOTECH_SECRET` | 与 AccountId 配对的签名密钥。仅保存在服务端 |
| `UPLOAD_DIR` | 导出图和编辑中间图的存储目录。以项目根目录启动时，默认写入 `uploads/`，通过 `/uploads/` 访问 |

[配置模块](backend/app/config.py) 优先读取操作系统环境变量。修改配置后重启后端。翻译、擦除和水印模板共用这组凭据，[API 客户端](backend/app/clients/pictech_api_client.py) 负责签名。

### 启动和验证

已激活虚拟环境的终端执行 `python run.py`。Windows PowerShell 沿用上面的虚拟环境时执行 `.\.venv\Scripts\python.exe run.py`。真实模式启动命令省略 `--demo`。

打开 [运行状态](http://127.0.0.1:8000/api/demo/status)。返回 `{"mode":"pictech","configured":true}` 表示已读取非空配置。要单独验证签名，可在浏览器中打开[主账号水印模板列表](http://127.0.0.1:8000/api/editor/templates/watermark)，确认接口成功返回。

打开 [编辑器](http://127.0.0.1:8000/)，真实模式默认从空画布开始。点击顶部「上传图片」并选择语言提交翻译。结果载入后，点「水印」查看当前账号的模板。调用真实服务可能产生费用，模板的创建和删除会修改对应账号的数据。服务异常时不会自动切换为内存演示。

### 主账号与子账号

分别打开 [子账号 shop-A](http://127.0.0.1:8000/?subAccountId=shop-A) 和 [子账号 shop-B](http://127.0.0.1:8000/?subAccountId=shop-B)。在 A 保存模板，B 不会看到它，两个账号可以使用相同的模板名。直接打开[主账号页面](http://127.0.0.1:8000/)可测试省略子账号的情况。

新增、列表、详情和删除都按当前请求的 `subAccountId` 处理。例如 `GET /api/editor/templates/watermark?subAccountId=shop-A`。子账号可以随请求变化，无需维护账号清单或重启服务。参见[接口调用示例](docs/watermark-templates.md#账号范围)。

本地演示使用[内存模板路由](backend/app/routers/demo_templates.py)，真实模式使用[PicTech 模板路由](backend/app/routers/editor_templates.py)。两种模式均可验证账号隔离。

示例仅监听 `127.0.0.1`，没有用户登录系统。能访问示例的人可指定任意子账号。部署到多人环境前，宿主后端必须根据登录态校验子账号归属和操作权限，包括主账号的访问权限。给他人试用请发干净的分享包，保留 `backend/.env.example`，排除 `backend/.env`、上传记录和虚拟环境。

## 前端结构与说明

[public/index.html](frontend/public/index.html) 提供页面入口。Fabric.js 随插件依赖安装，无需手动插入全局脚本。[App.vue](frontend/src/App.vue) 管理图片列表、当前选中项和按钮开关。[ImageEditorWithCropRatios.vue](frontend/src/ImageEditorWithCropRatios.vue) 将数据和事件转交给插件的 `ImageEditor`，并在内置裁剪比例旁增加自定义宽高比。

### 如何去掉示例图片

分享包用户打开 `frontend/dist/editor-config.json`，把 `showDemoImages` 改为 `false`，保存并刷新网页。源码用户修改 [frontend/public/editor-config.json](frontend/public/editor-config.json)，部署前重新执行 `npm run build`。以下配置保留自己的图片记录。

```json
{
  "showDemoImages": false,
  "showSidebar": true,
  "buttonConfig": {}
}
```

- 默认值 `"auto"` 只在 `--demo` 下展示横图和竖图。关闭后，页面不再请求两张样图，也会移除试用说明。
- 想只显示编辑器，把 `showSidebar` 设为 `false`。想隐藏模拟保存按钮，将 `buttonConfig` 改为 `{ "save": false }`。
- 要从交付包中彻底移除样图，直接使用 `-no-samples.zip` 版本，或按文末步骤生成。

### 按钮配置

示例会将 `editor-config.json` 中的 `buttonConfig` 与 `App.vue` 的 `defaultButtons` 合并。只想隐藏擦除和画布保存时，写入 `"buttonConfig": { "erase": false, "save": false }` 即可。水印模板仍可以保存。

以下是全部按钮及其默认值。直接嵌入插件时可将这个对象作为 `:button-config="buttons"` 传给 `ImageEditor`。

```javascript
const buttons = {
  upload: true,    // 上传图片并翻译
  addText: true,   // 添加文本
  restore: true,   // 局部恢复原图
  crop: true,      // 裁剪与边缘对齐
  watermark: true, // 水印与模板
  dimension: true, // 绘制标尺
  undo: true,      // 撤销
  redo: true,      // 重做
  erase: true,     // 云端擦除
  export: true,    // 导出图片
  save: true,      // 保存画布
  reset: true,     // 复原画布
  compare: true,   // 对照原图
}
```

本地演示或凭据未配置时，页面会关闭 `upload` 和 `erase`。没有样图时，开启翻译的空画布只显示「上传图片」，关闭翻译则提供「打开本地图片」。载入图片后显示其余已启用的工具。

### 插件注册与接口配置

[frontend/src/main.js](frontend/src/main.js) 创建 Vue 应用、引入插件样式，并把接口指向 FastAPI。已有 Vue 项目可复用以下注册方式，将 `subAccountId` 的来源换成当前登录用户。

```javascript
import { createApp } from 'vue'
import App from './App.vue'
import ImageEditorPlugin from 'vue-pic-tech-editor'
import 'vue-pic-tech-editor/dist/vue-pic-tech-editor.css'

const subAccountId = new URLSearchParams(window.location.search).get('subAccountId')?.trim() || ''
const app = createApp(App, { subAccountId })
app.use(ImageEditorPlugin, {
  apiConfig: {
    UPLOAD_API: '/api/translate/upload',
    URL_API: '/api/translate/url',
    RESULT_API: '/api/translate/result',
    SAVE_API: '/api/translate/save',
    UPLOAD_EXPORT_IMG_API: '/api/translate/uploadExportedImage',
    IO_IN_PAINT_API: '/api/translate/iopaint',
    UPLOAD_IO_IN_PAINT_IMG_API: '/api/translate/uploadIoInpaintImage',
    ANNOTATION_TEMPLATES_API: subAccountId
      ? '/api/editor/subaccounts/' + encodeURIComponent(subAccountId) + '/templates'
      : '/api/editor/templates',
  },
})
app.mount('#app')
```

编辑器会在模板地址后追加 `/watermark` 和模板 ID。FastAPI 将兼容路径中的子账号转换为上游请求参数。示例在页面加载时读取子账号，切换账号时请使用新 URL 重新加载。

### 接入自己的图片

- 空白画布使用 `{ Data: {} }`。已有图片可将 `{ RequestId: 'product-42', Data: { SourceUrl: '/uploads/product-42.jpg' } }` 传给 `initial-data`，替换为唯一的图片 ID 和可访问的地址。
- 翻译完成后，`new-result` 会返回完整结果。示例按 `RequestId` 更新列表并切到新图。收到 `save-result` 时只更新对应记录。直接嵌入可参考[业务页面示例](docs/configuration.md#3-接入现有-vue-页面)。
- 选中翻译文字可以使用「恢复原图」，恢复后可用「恢复文字」。擦除和局部恢复使用 `UPLOAD_IO_IN_PAINT_IMG_API` 保存中间图，开发和部署时都要保证 `/uploads/` 可访问。

## 旧版升级指南

### 从 2.0.3 或 2.0.4 升级到 2.0.8

如果你在自己的 Vue 3 工程中引入了旧版插件，在包含 `package.json` 的前端目录运行以下命令。已拿到当前示例源码的用户直接按[源码构建步骤](#从源码构建前端)安装锁定版本即可。

```bash
npm install --save-exact vue-pic-tech-editor@2.0.8
npm ls vue vue-pic-tech-editor @vue/compiler-sfc --depth=0
```

| 检查项 | 升级时的操作 |
| --- | --- |
| 保留原业务配置 | 保留 `backend/.env`、上传目录、登录校验、原有画布保存逻辑和业务图片来源。示例的画布保存只模拟成功 |
| 按钮和初始图片 | 沿用旧版 `myButtonConfig` 时可增加 `watermark` 与 `dimension`。使用新版示例时，将原来的开关迁移到 `editor-config.json` 的 `buttonConfig`，用 `"showDemoImages": false` 保持空白启动 |
| 水印模板 | 在原有 `apiConfig` 中增加 `ANNOTATION_TEMPLATES_API`。后端接入[模板列表、创建、详情和删除接口](docs/watermark-templates.md#接口约定)，按请求传入当前子账号 |
| 代理和静态文件 | 检查 `/api/`、`/uploads/` 均转发到 FastAPI。迁移新版 `App.vue` 时，一并复制 `src/ImageEditorWithCropRatios.vue` 和 `public/editor-config.json` 到前端工程相应目录 |
| 更新与验证 | 执行 `npm run build`，部署完整的 `dist/` 并重启更新后的后端。先试原有翻译、恢复和导出，再按下文验证水印、标尺和裁剪 |

### 用两张图验证 2.0.8

标准版以 `--demo` 启动即可。无样图版保留侧栏，点「打开本地图片」一次选择一张横图和一张竖图。

1. 选横图，点画布左侧的「水印」，输入品牌文字，拖到右下角，点「保存模板」。
2. 点「完成」后切到竖图，再打开「水印」。最近保存的模板排在「我的模板」最前面，点一下就能添加。检查相对右边、下边的距离是否保持一致。
3. 点击已有水印可修改。点「＋ 新建」应保留第一个水印，并能添加第二个。选中已有水印时，点模板会替换当前水印。可从「我的模板 → 管理」删除测试模板。
4. 点「标尺 → 绘制标尺」，在图上拖动。切换到 `px` 并留空数值可测量原图像素距离。默认文字黑色、背景透明。标尺面板不请求模板。
5. 在横图上选 1:1 裁剪，试「靠左」「靠右」，再选 16:9 试「靠上」「靠下」。点击「确认裁剪」后导出。

**画布保存和水印模板是两件事。** 示例中的 `/api/translate/save` 仅模拟成功，当前页面通过 `save-result` 保留各图片的编辑记录，刷新会丢失画布记录。需要成品时请导出图片。水印模板由独立接口管理，详见[模板接口与签名说明](docs/watermark-templates.md)。

## 客户自己保存水印模板

如果已有用户系统和数据库，可以只替换水印模板的存储服务，保留原有图片翻译、擦除和画布保存流程。

1. 在业务库执行 [MySQL 建表脚本](docs/editor_annotation_template.mysql.sql)，或按字段映射复用现有表。
2. 按[客户自存接口规范](docs/self-hosted-templates.md)实现列表、新建、详情和删除。后端复用现有登录态，四个操作都按主账号和子账号隔离。可导入 [OpenAPI 文件](docs/watermark-templates.openapi.yaml)调试。
3. 将 [main.js](frontend/src/main.js) 中的 `ANNOTATION_TEMPLATES_API` 指向客户的同源后端前缀。插件会追加 `/watermark` 和模板 ID。后端需实际接管这些请求，单独建表不会切换存储服务。

默认示例仍使用本地内存或 PicTech 托管服务。只需将接口资料发给客户开发人员时，运行 `python package_demo.py --templates-only`。

## API 接口速查

启动后端后打开 [FastAPI 交互文档](http://127.0.0.1:8000/docs)。文档会按启动模式显示可用接口。翻译、结果查询和云端擦除仅在真实模式注册，相关代码见 [translate.py](backend/app/routers/translate.py)。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/demo/status` | 查询运行模式和凭据配置状态 |
| GET、POST | `/api/editor/templates/watermark` | 列出、创建水印模板 |
| GET、DELETE | `/api/editor/templates/watermark/{id}` | 读取、删除指定模板 |
| POST | `/api/translate/upload` | 通过上传文件提交翻译 |
| POST | `/api/translate/url` | 通过图片 URL 提交翻译 |
| POST | `/api/translate/base64` | 通过 Base64 图片提交翻译 |
| GET | `/api/translate/result/{request_id}` | 查询指定翻译任务的结果 |
| POST | `/api/translate/iopaint` | 提交图片和蒙版进行擦除 |
| POST | `/api/translate/save` | 模拟保存画布，接入时替换为业务持久化逻辑 |
| POST | `/api/translate/uploadExportedImage` | 写入导出图片并返回文件路径 |
| POST | `/api/translate/uploadIoInpaintImage` | 写入擦除或恢复产生的中间图 |

导出图和中间图由[文件服务](backend/app/services/translation_service.py)写入 `UPLOAD_DIR`。请根据业务需求控制访问权限并定期清理。首页返回 404 时，检查 `frontend/dist/index.html` 是否存在，构建后重启 FastAPI。模板请求异常时请查阅[常见错误](docs/watermark-templates.md#常见错误)。

## 开发模式提示

1. 在项目根目录启动后端。`python run.py` 会在修改 Python 代码后自动重载。`python run.py --demo` 关闭自动重载，重启会清空本地模板。
2. 另开终端，进入 `frontend` 目录执行 `npm run serve`，打开 [Vue 开发页](http://localhost:8080/)。修改 Vue 组件时可直接预览，无需反复构建。
3. [vue.config.js](frontend/vue.config.js) 已将接口和图片代理到同一个后端。修改后端端口时，请同时调整下面两个 `target` 并重启开发服务器。

```javascript
const path = require('path')

module.exports = {
  outputDir: path.resolve(__dirname, './dist'),
  indexPath: 'index.html',
  publicPath: './',
  productionSourceMap: false,
  devServer: {
    proxy: {
      '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true },
      '/uploads': { target: 'http://127.0.0.1:8000', changeOrigin: true },
    },
  },
}
```

[FastAPI 入口](backend/app/main.py) 允许本机 `http://localhost:8080` 和 `http://127.0.0.1:8080` 跨域访问。Vue 开发代理只在开发服务器生效。独立部署请参考[前后台分开部署](docs/configuration.md#4-前后台分开部署)。

## 自动测试

### 测试运行中的服务

保持后端运行，在项目根目录另开终端并激活同一个虚拟环境。Windows 可使用 `.\.venv\Scripts\python.exe` 替代 `python`。

```bash
python check_templates.py
python check_templates.py --sub-account-id shop-A
```

脚本访问 `127.0.0.1:8000`，依次检查创建、列表、详情、同名冲突、删除和删除后查询。预期状态码为 `201 → 200 → 200 → 409 → 200 → 404`。脚本使用唯一名称，只按本次创建返回的 ID 清理测试记录。建议先在本地演示中运行。

### 离线测试签名和错误处理

无需启动服务或配置账号。测试会模拟上游响应，校验请求签名、主子账号隔离、请求体大小限制和异常状态。

```bash
python -m pip install -r backend/requirements-test.txt
python -m unittest discover -s backend/tests -v
```

## 重新打包

在项目根目录按需运行。标准版和无样图版需先构建前端，均包含源码、编译好的前端、配置指南、模板自存资料和测试脚本。单独打包接口资料无需构建前端。

| 命令 | `releases/` 下的输出 | 适用场景 |
| --- | --- | --- |
| `python package_demo.py` | `pictech-editor-vue3-2.0.8.zip` | 标准版，保留项目中的样图和说明截图 |
| `python package_demo.py --without-demo-images` | `pictech-editor-vue3-2.0.8-no-samples.zip` | 无样图版，移除两套样图和截图，包内两份配置均关闭样图 |
| `python package_demo.py --templates-only` | `pictech-watermark-templates-2.0.8.zip` | 客户自存水印模板的接口说明、OpenAPI 文件和建表脚本 |

打包不会修改本地配置或删除原图。脚本跳过本机 `.env`、虚拟环境、上传目录、Git 记录和 Node.js 依赖。分享前请确认源码、前端配置和静态资源中没有私密内容。

## 贡献

欢迎通过 Issue 或 Pull Request 反馈问题和改进建议。请附上插件版本、启动模式、复现步骤以及预期和实际结果。提交日志或截图前，请移除账号凭据和用户图片等敏感信息。
