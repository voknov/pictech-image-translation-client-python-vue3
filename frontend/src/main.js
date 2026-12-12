// src/main.js

import { createApp } from 'vue'
import App from './App.vue'

// 1. 导入你的插件包
import ImageEditorPlugin from 'vue-pic-tech-editor';

// 2. 【重要】导入插件打包好的CSS
// 这个路径会指向 node_modules/vue-pic-tech-editor/dist/vue-pic-tech-editor.css
import 'vue-pic-tech-editor/dist/vue-pic-tech-editor.css';

// 3. （可选）准备你的自定义API配置
// 用户需要根据他们自己的后端服务地址来填写这里
const userApiConfig = {
  UPLOAD_API: '/api/translate/upload',
  URL_API: '/api/translate/url',
  RESULT_API: '/api/translate/result',
  UPLOAD_EXPORT_IMG_API: '/api/translate/uploadExportedImage',
  SAVE_API: '/api/translate/save',
  IO_IN_PAINT_API: '/api/translate/iopaint',
  UPLOAD_IO_IN_PAINT_IMG_API: '/api/translate/uploadIoInpaintImage',
  // 插件自行追加 /watermark 和模板 ID。API 密钥由 FastAPI 持有。
  ANNOTATION_TEMPLATES_API: '/api/editor/templates',
};

// 4. 创建 Vue 3 应用并安装插件
const app = createApp(App)

app.use(ImageEditorPlugin, {
  apiConfig: userApiConfig
})

app.mount('#app')
