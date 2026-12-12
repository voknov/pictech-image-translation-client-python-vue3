<template>
  <div class="demo-app">
    <aside v-if="options?.showSidebar" class="demo-sidebar" aria-label="图片列表">
      <header class="demo-brand">
        <svg viewBox="0 0 32 32" width="32" height="32" fill="none" aria-hidden="true">
          <rect width="32" height="32" rx="9" fill="#186cbc"/>
          <path d="M8 23V9h10a5 5 0 0 1 0 10h-5" stroke="white" stroke-width="3" stroke-linecap="round"/>
          <circle cx="14" cy="14" r="2" fill="#a3e1eb"/>
        </svg>
        PicTech <span>v{{ editorPackage.version }}</span>
      </header>

      <button v-if="canOpenLocal && currentId" class="open-local" type="button" @click="fileInput.click()">打开本地图片</button>
      <div v-if="images.length" class="demo-gallery">
        <h2>{{ showDemoImages ? '测试图片' : '图片记录' }}</h2>
        <button v-for="item in images" :key="item.RequestId" type="button"
          :aria-pressed="item.RequestId === currentId" @click="currentId = item.RequestId">
          <img :src="item.Data.SourceUrl" alt="">
          <span>{{ samples[item.RequestId]?.title || (fileNames.has(item.RequestId) ? '本地图片' : '翻译结果') }}
            <small>{{ samples[item.RequestId]?.size || fileNames.get(item.RequestId) || item.RequestId }}</small>
          </span>
        </button>
      </div>

      <div v-if="showDemoImages" class="demo-guide">
        <h2>试用水印模板</h2>
        <ol>
          <li>点「水印」，输入文字并拖到合适的位置。</li>
          <li>点「保存模板」，再切换到另一张图片。</li>
          <li>打开「水印」，在「我的模板」中点选刚保存的模板。</li>
        </ol>
      </div>
      <footer class="demo-status" role="status">
        <strong>{{ modeTitle }}</strong>
        <p v-if="subAccountId" class="demo-sub-account" :title="subAccountId">子账号 · {{ subAccountId }}</p>
        <p>{{ modeNote }}</p>
      </footer>
    </aside>

    <main v-if="options" id="editor-container-wrapper">
      <input v-if="canOpenLocal" ref="fileInput" type="file" hidden accept="image/png,image/jpeg,image/webp"
        :multiple="options.showSidebar" @change="openLocalImages">
      <div v-if="canOpenLocal && !currentId" class="editor-empty">
        <button class="open-local" type="button" @click="fileInput.click()">打开本地图片</button>
        <p>支持 PNG、JPG 和 WebP，直接编辑，无需翻译。</p>
        <p v-if="!options.showSidebar && mode !== 'demo'">{{ modeNote }}</p>
      </div>
      <ImageEditorWithCropRatios
        v-else
        :key="currentId"
        :initial-data="current"
        :button-config="currentId ? buttons : emptyButtons"
        @new-result="updateImage($event, true)"
        @save-result="updateImage($event, false)"
      />
      <p v-if="!currentId && buttons.upload" class="editor-empty upload-hint">点击上方「上传图片」开始翻译</p>
    </main>
    <main v-else class="editor-empty" role="status">{{ configError || '正在加载编辑器…' }}</main>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onBeforeUnmount } from 'vue';
import editorPackage from 'vue-pic-tech-editor/package.json';
import ImageEditorWithCropRatios from './ImageEditorWithCropRatios.vue';

defineProps({ subAccountId: { type: String, default: '' } });

const samples = {
  landscape: { title: '横图', size: '1200 × 800' },
  portrait: { title: '竖图', size: '800 × 1200' },
};
const options = ref(null);
const configError = ref('');
const showDemoImages = computed(() => options.value?.showDemoImages === 'auto'
  ? mode.value === 'demo' : options.value?.showDemoImages);
const images = ref([]);
const currentId = ref(null);
const emptyData = { Data: {} };
const current = computed(() => images.value.find(item => item.RequestId === currentId.value) || emptyData);

// 没有样图和翻译入口时，允许从本机选图直接编辑。
const canOpenLocal = computed(() => !showDemoImages.value && !buttons.value.upload);
const fileInput = ref(null);
const fileNames = new Map();
function openLocalImages(event) {
  const files = Array.from(event.target.files);
  event.target.value = '';
  const added = files.map(file => {
    const url = URL.createObjectURL(file);
    fileNames.set(url, file.name);
    return { RequestId: url, Data: { SourceUrl: url } };
  });
  if (!added.length) return;
  images.value.unshift(...added);
  currentId.value = added[0].RequestId;
}
onBeforeUnmount(() => fileNames.forEach((_, url) => URL.revokeObjectURL(url)));

// 保存完成后只更新对应图片。用户在等待保存时切换图片，也不会被切回去。
function updateImage(result, activate) {
  const index = images.value.findIndex(item => item.RequestId === result.RequestId);
  if (index === -1) images.value.unshift(result);
  else images.value[index] = result;
  if (activate) currentId.value = result.RequestId;
}

const mode = ref('loading');
const modes = {
  loading: ['连接中', '正在检查后端服务…'],
  demo: ['本地演示', '模板仅保存在内存中，重启后清空。'],
  pictech: ['PicTech 接口', '模板保存在当前账号下。'],
  missing: ['待配置账号', '请填写 backend/.env 并重启，或用 --demo 试用。'],
  error: ['后端未连接', '请启动 FastAPI 后刷新页面。'],
};
const modeTitle = computed(() => modes[mode.value][0]);
const modeNote = computed(() => modes[mode.value][1]);
const defaultButtons = {
  upload: true, erase: true,
  addText: true, restore: true, crop: true, watermark: true, dimension: true,
  undo: true, redo: true, export: true, save: true, reset: true, compare: true,
};
const emptyButtons = Object.fromEntries(Object.keys(defaultButtons).map(key => [key, key === 'upload']));
const buttons = computed(() => {
  const enabled = { ...defaultButtons, ...options.value?.buttonConfig };
  if (mode.value !== 'pictech') enabled.upload = enabled.erase = false;
  return enabled;
});

async function readOptions() {
  const response = await fetch('/editor-config.json', { cache: 'no-store' });
  if (!response.ok) throw new Error();
  const config = await response.json();
  const { showDemoImages = 'auto', showSidebar = true, buttonConfig = {} } = config;
  if (typeof config !== 'object' || Array.isArray(config) ||
      !['auto', true, false].includes(showDemoImages) || typeof showSidebar !== 'boolean' ||
      !buttonConfig || typeof buttonConfig !== 'object' || Array.isArray(buttonConfig) ||
      Object.entries(buttonConfig).some(([key, value]) => !Object.hasOwn(defaultButtons, key) || typeof value !== 'boolean')) {
    throw new Error();
  }
  return { showDemoImages, showSidebar, buttonConfig };
}

async function readMode() {
  try {
    const response = await fetch('/api/demo/status', { cache: 'no-store' });
    if (!response.ok) throw new Error();
    const status = await response.json();
    return status.mode === 'demo' ? 'demo' : status.configured ? 'pictech' : 'missing';
  } catch {
    return 'error';
  }
}

onMounted(async () => {
  try {
    [options.value, mode.value] = await Promise.all([readOptions(), readMode()]);
  } catch {
    configError.value = '无法读取 editor-config.json，请检查文件路径、JSON 格式和开关值后刷新。';
    return;
  }
  if (showDemoImages.value) {
    images.value = Object.keys(samples).map(id => ({
      RequestId: id, Data: { SourceUrl: '/' + id + '.png' },
    }));
    currentId.value = images.value[0].RequestId;
  }
});
</script>

<style>
html, body, #app { height: 100%; margin: 0; }
.demo-app {
  display: flex;
  height: 100%;
  background: #f4f8fc;
  font: 14px/1.55 -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  color: #20364c;
}
.demo-sidebar {
  display: flex;
  flex-direction: column;
  gap: 24px;
  flex: 0 0 222px;
  padding: 20px 14px;
  overflow: auto;
  border-right: 1px solid #dfe9f3;
  background: white;
  box-sizing: border-box;
}
.demo-brand { display: flex; align-items: center; gap: 8px; font-size: 20px; font-weight: 680; }
.demo-brand span { margin-left: auto; padding: 2px 7px; color: #316797; background: #edf5fc; border-radius: 6px; font-size: 12px; }
.demo-sidebar h2 { margin: 0 0 10px; font-size: 14px; font-weight: 600; }
.demo-gallery { flex: 0 0 auto; max-height: 45vh; overflow: auto; }
.demo-gallery button {
  display: flex;
  align-items: center;
  gap: 11px;
  width: 100%;
  padding: 8px;
  margin-bottom: 8px;
  border: 1px solid #dfe9f3;
  border-radius: 10px;
  color: inherit;
  background: #fff;
  text-align: left;
  cursor: pointer;
  font: inherit;
}
.demo-gallery button:hover { background: #f5f9fd; }
.demo-gallery button[aria-pressed=true] { border-color: #227ac9; background: #eff7ff; color: #155b9c; }
.demo-gallery img { width: 64px; height: 60px; border-radius: 6px; object-fit: contain; background: #e8edf3; }
.demo-gallery span { font-weight: 600; min-width: 0; }
.demo-gallery small { display: block; overflow: hidden; text-overflow: ellipsis; font-size: 12px; color: #61748a; font-weight: 400; }
.demo-guide { padding: 0 4px; }
.demo-guide ol { list-style: decimal; margin: 0; padding-left: 18px; }
.demo-guide li { color: #546a81; margin: 8px 0; font-size: 13px; }
.demo-status { min-width: 0; margin-top: auto; border-top: 1px solid #e2e9f1; padding: 14px 4px 0; }
.demo-sub-account { overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.demo-status strong { font-size: 13px; }
.demo-status p { margin: 4px 0 0; color: #556b82; font-size: 12px; }
#editor-container-wrapper { flex: 1; min-width: 0; min-height: 0; display: flex; position: relative; }
.editor-empty { margin: auto; text-align: center; padding: 16px; color: #546a81; }
.upload-hint { position: absolute; inset: 0; height: fit-content; pointer-events: none; }
.open-local { flex: none; background: #186cbc; color: #fff; border: none; border-radius: 8px; padding: 10px 16px; font: inherit; cursor: pointer; }
.open-local:hover { background: #125996; }
@media (max-width: 940px) {
  .demo-app { flex-direction: column; }
  .demo-sidebar { flex: none; flex-direction: row; align-items: center; gap: 8px; padding: 6px 10px; border: 0; }
  .demo-gallery { display: flex; gap: 6px; min-height: 0; max-width: 66%; }
  .demo-gallery button { flex: none; width: auto; font-size: 12px; gap: 6px; margin: 0; padding: 4px 8px; }
  .demo-gallery img { width: 32px; height: 32px; }
  .demo-brand, .demo-guide, .demo-gallery h2, .demo-gallery small { display: none; }
  .demo-status { border: 0; margin: 0 0 0 auto; padding: 0; }
  .demo-status p { margin: 0; font-size: 11px; }
}
</style>
