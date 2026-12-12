# PicTech 图片编辑器 2.0.8 接入示例

Vue 3.5 + FastAPI，前端锁定 npm 发布版 `vue-pic-tech-editor@2.0.8`。首次试用请看[启动本地演示](#1-启动本地演示)。接入自己的系统请看 **[前后台配置指南](docs/configuration.md)**。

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

### 如何选择运行模式

| 想做什么 | 启动命令 | 模板保存位置 |
| --- | --- | --- |
| 先试用编辑器，无需账号 | `python run.py --demo` | 本机 FastAPI 进程内存，重启清空 |
| 验证实际账号、图片翻译和擦除 | 配置 `backend/.env` 后运行 `python run.py` | PicTech 服务端，按主账号和子账号隔离 |

两种模式使用同一个本机端口。切换前先按 Ctrl+C 停掉原进程。可从侧栏或 [运行状态](http://127.0.0.1:8000/api/demo/status) 确认当前模式。

![在竖图上套用横图保存的水印](docs/demo.png)

## 1. 启动本地演示

解压后进入包含 `run.py` 的项目根目录。建议使用 Python 3.10 或更高版本。**分享包已带编译好的 `frontend/dist`，可以直接运行，无需安装 Node.js。** 如果从 Git 拉取源码，请先按下方「从源码构建前端」生成该目录。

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

打开 [编辑器](http://127.0.0.1:8000/)，确认显示「本地演示」。标准包默认显示两张样图。关闭样图后，点「打开本地图片」选择自己的文件。此模式隐藏上传翻译和云端擦除入口。模板在刷新页面后仍可用，重启后清空。

### 测试多个子账号

分别打开 [子账号 shop-A](http://127.0.0.1:8000/?subAccountId=shop-A) 和 [子账号 shop-B](http://127.0.0.1:8000/?subAccountId=shop-B)。在 A 保存模板，B 不会看到它，两个账号可以使用相同的模板名。直接打开[主账号页面](http://127.0.0.1:8000/)可测试省略子账号的情况。

新增、列表、详情和删除都按当前请求的 `subAccountId` 处理。例如 `GET /api/editor/templates/watermark?subAccountId=shop-A`。子账号可以随请求变化，无需维护账号清单或重启服务。参见[接口调用示例](docs/watermark-templates.md#账号范围)。

### 用两张图验证 2.0.8

1. 选横图，点画布左侧的「水印」，输入品牌文字，拖到右下角，点「保存模板」。
2. 点「完成」后切到竖图，再打开「水印」。最近保存的模板排在「我的模板」最前面，点一下就能添加。检查相对右边、下边的距离是否保持一致。
3. 点击已有水印可修改。点「＋ 新建」应保留第一个水印，并能添加第二个。选中已有水印时，点模板会替换当前水印。可从「我的模板 → 管理」删除测试模板。
4. 点「标尺 → 绘制标尺」，在图上拖动。切换到 `px` 并留空数值可测量原图像素距离。默认文字黑色、背景透明。标尺面板不请求模板。
5. 在横图上选 1:1 裁剪，试「靠左」「靠右」，再选 16:9 试「靠上」「靠下」。点击「确认裁剪」后导出。

**画布保存和水印模板是两件事。** 示例中的 `/api/translate/save` 仅模拟成功，当前页面通过 `save-result` 保留各图片的编辑记录，刷新会丢失画布记录。需要成品时请导出图片。水印模板由独立接口管理，详见[模板接口与签名说明](docs/watermark-templates.md)。

## 2. 使用真实 PicTech 接口

首次配置时，将 `backend/.env.example` 复制为 `backend/.env`，已有配置请直接修改。填入自己的 PicTech API 账号与密钥。

```dotenv
PICOTECH_BASE_URL=https://pictech.top/pictech/commonapi
PICOTECH_API_KEY=你的AccountId
PICOTECH_SECRET=你的SecretKey
UPLOAD_DIR=uploads
```

- 图片翻译、擦除和模板共用凭据。保持网关前缀，基础地址末尾不用追加 `/api/editor/templates`。
- `PICOTECH_API_KEY` 同时用作签名账号和模板主账号。子账号由每次模板请求传入，省略或留空时使用主账号。
- 操作系统环境变量优先于 `backend/.env`。修改后重启后端。

```bash
python run.py
```

打开 [编辑器](http://127.0.0.1:8000/)，页面显示「PicTech 接口」表示已读取配置。默认从空画布开始，点击顶部「上传图片」并选择语言提交翻译。结果载入后，点「水印」查看当前账号的模板。调用真实服务可能产生费用，模板的创建和删除会修改对应账号的数据。服务异常时不会自动切换为内存演示。

示例仅监听 `127.0.0.1`，没有用户登录系统。能访问示例的人可指定任意子账号。部署到多人环境前，宿主后端必须根据登录态校验子账号归属和操作权限，包括主账号的访问权限。给他人试用请发干净的分享包，保留 `backend/.env.example`，排除 `backend/.env`、上传记录和虚拟环境。

## 3. 自动测试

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

## 4. 从源码构建前端

使用 Node.js 22 和 npm 10。在项目根目录执行。锁文件已固定插件版本，浏览器端不需要额外加载 Fabric.js。

```bash
cd frontend
npm ci --ignore-scripts
npm ls vue vue-pic-tech-editor @vue/compiler-sfc --depth=0
npm run build
cd ..
```

前端独立开发时，在一个终端启动后端，另一个终端进入 `frontend` 运行 `npm run serve`。打开 [Vue 开发页](http://localhost:8080/)，`vue.config.js` 会把 `/api` 和 `/uploads` 代理给本机 8000 端口。

| 位置 | 用途 |
| --- | --- |
| [frontend/public/editor-config.json](frontend/public/editor-config.json) | 示例图、外侧栏和工具按钮的开关 |
| [backend/.env.example](backend/.env.example) | 服务端账号、密钥、上游地址和文件目录 |
| [frontend/src/main.js](frontend/src/main.js) | 注册插件、样式和同源 API 地址 |
| [frontend/src/App.vue](frontend/src/App.vue) | 样图、翻译记录、功能开关和事件处理 |
| [frontend/src/ImageEditorWithCropRatios.vue](frontend/src/ImageEditorWithCropRatios.vue) | 在插件内置裁剪比例旁增加自定义宽高比 |
| [backend/app/main.py](backend/app/main.py) | 选择运行模式，挂载路由和静态资源 |
| [backend/app/routers/editor_templates.py](backend/app/routers/editor_templates.py) | 真实模板接口、账号范围检查、错误处理 |
| [backend/app/clients/pictech_api_client.py](backend/app/clients/pictech_api_client.py) | PicTech API 签名及转发 |
| [backend/app/routers/demo_templates.py](backend/app/routers/demo_templates.py) | 本地演示的内存模板，仅用于试用 |

## 5. 接口速查

运行后端后打开 [FastAPI 交互文档](http://127.0.0.1:8000/docs)。文档随启动模式显示可用接口。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/demo/status` | 查看启动模式、是否配置凭据，不返回密钥 |
| GET、POST | `/api/editor/templates/watermark` | 列表、创建水印模板 |
| GET、DELETE | `/api/editor/templates/watermark/{id}` | 获取详情、删除模板 |
| POST | `/api/translate/upload`、`/api/translate/url`、`/api/translate/base64` | 真实模式下提交翻译任务 |
| GET | `/api/translate/result/{request_id}` | 查询翻译结果 |
| POST | `/api/translate/iopaint` | 真实模式下调用图片擦除 |
| POST | `/api/translate/save` | 模拟保存画布 |
| POST | `/api/translate/uploadExportedImage`、`/api/translate/uploadIoInpaintImage` | 写入导出文件和编辑中间图，通过 `/uploads/` 访问 |

根页面返回 404 时，检查 `frontend/dist/index.html` 是否存在，构建后重启 FastAPI。若接口异常，请查阅[常见错误](docs/watermark-templates.md#常见错误)。

## 6. 重新打包

完成前端构建后，在项目根目录按需运行。两个压缩包都包含源码、编译好的前端、配置指南和测试脚本。

| 命令 | `releases/` 下的输出 | 适用场景 |
| --- | --- | --- |
| `python package_demo.py` | `pictech-editor-vue3-2.0.8.zip` | 标准版，保留项目中的样图和说明截图 |
| `python package_demo.py --without-demo-images` | `pictech-editor-vue3-2.0.8-no-samples.zip` | 无样图版，移除两套样图和截图，包内两份配置均关闭样图 |

打包不会修改本地配置或删除原图。脚本跳过本机 `.env`、虚拟环境、上传目录、Git 记录和 Node.js 依赖。分享前请确认源码、前端配置和静态资源中没有私密内容。
