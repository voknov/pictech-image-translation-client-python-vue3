// src/main.js

import { createApp } from 'vue'
import App from './App.vue'

// 1. 导入你的插件包
import ImageEditorPlugin from 'vue-pic-tech-editor';

// 2. 【重要】导入插件打包好的CSS
// 这个路径会指向 node_modules/vue-pic-tech-editor/dist/vue-pic-tech-editor.css
import 'vue-pic-tech-editor/dist/vue-pic-tech-editor.css';

// 3. 示例从当前页面的 URL 取子账号。正式接入时由宿主登录态提供，后端校验权限。
const subAccountId = new URLSearchParams(window.location.search).get('subAccountId')?.trim() || '';
const userApiConfig = {
  UPLOAD_API: '/api/translate/upload',
  URL_API: '/api/translate/url',
  RESULT_API: '/api/translate/result',
  UPLOAD_EXPORT_IMG_API: '/api/translate/uploadExportedImage',
  SAVE_API: '/api/translate/save',
  IO_IN_PAINT_API: '/api/translate/iopaint',
  UPLOAD_IO_IN_PAINT_IMG_API: '/api/translate/uploadIoInpaintImage',
  // 2.0.8 会追加 /watermark 和模板 ID，FastAPI 把路径里的子账号转换为上游查询参数。
  ANNOTATION_TEMPLATES_API: subAccountId
    ? '/api/editor/subaccounts/' + encodeURIComponent(subAccountId) + '/templates'
    : '/api/editor/templates',
};

// 4. 创建 Vue 3 应用并安装插件
const app = createApp(App, { subAccountId })

app.use(ImageEditorPlugin, {
  apiConfig: userApiConfig
})

app.mount('#app')
