<template>
  <ImageEditor ref="editor" v-bind="$attrs" />

  <Teleport v-if="cropTools" :to="cropTools">
    <div class="custom-crop-ratio" @keydown.enter.stop>
      <button
        type="button"
        :class="{ active: customRatioSelected }"
        :aria-expanded="showCustomRatio"
        @click="showCustomRatio = !showCustomRatio"
      >自定义</button>
      <form v-if="showCustomRatio" @submit.prevent="applyCustomRatio" @input="ratioError = ''">
        <input v-model.number="ratioWidth" type="number" min="0" step="any" required aria-label="比例宽度" placeholder="宽" />
        <span aria-hidden="true">:</span>
        <input v-model.number="ratioHeight" type="number" min="0" step="any" required aria-label="比例高度" placeholder="高" />
        <button type="submit">应用</button>
        <span v-if="ratioError" class="ratio-error" role="alert">{{ ratioError }}</span>
      </form>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, ref, shallowRef, watch } from 'vue';

defineOptions({ inheritAttrs: false });

const editor = ref(null);
const cropTools = shallowRef(null);
const showCustomRatio = ref(false);
const ratioWidth = ref('');
const ratioHeight = ref('');
const ratioError = ref('');
let cropSize;

const customRatioSelected = computed(() => {
  const instance = editor.value;
  return instance?.cropAspectRatio != null &&
    !instance.cropAspectPresets.some(preset => preset.value === instance.cropAspectRatio);
});

watch(editor, instance => {
  if (!instance) return;
  instance.cropAspectPresets.push(
    { label: '3:4', value: 3 / 4 },
    { label: '9:16', value: 9 / 16 },
  );
});

// The editor renders its crop toolbar only while crop mode is active.
watch(() => editor.value?.isCropModeActive, active => {
  cropTools.value = active ? editor.value.$el.querySelector('#crop-toolbar .crop-tool-section') : null;
  if (active) {
    cropSize = editor.value.cropDimensions;
  } else {
    showCustomRatio.value = false;
    ratioWidth.value = '';
    ratioHeight.value = '';
    ratioError.value = '';
  }
}, { flush: 'post' });

watch([showCustomRatio, ratioError], () => {
  if (editor.value?.isCropModeActive) editor.value.scheduleCanvasResize();
});

function applyCustomRatio() {
  const ratio = ratioWidth.value / ratioHeight.value;
  if (!Number.isFinite(ratio) || ratio <= 0) {
    ratioError.value = '宽和高须大于 0';
    return;
  }
  if (ratio > cropSize.width || 1 / ratio > cropSize.height) {
    ratioError.value = '当前图片尺寸无法应用此比例';
    return;
  }
  editor.value.setCropAspectRatio(ratio);
}
</script>

<style scoped>
:global(#editor-container-wrapper #crop-toolbar),
:global(#editor-container-wrapper #crop-toolbar .crop-tool-section) {
  flex-wrap: wrap;
}

.custom-crop-ratio,
.custom-crop-ratio form {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.custom-crop-ratio button,
.custom-crop-ratio input {
  padding: 6px 10px;
  border: 1px solid #d7e7f7;
  border-radius: 9px;
  background: #fff;
  color: #2f4f70;
  font-size: 13px;
}

.custom-crop-ratio button {
  font-weight: 600;
  cursor: pointer;
}

.custom-crop-ratio button:hover,
.custom-crop-ratio button.active {
  border-color: #88bdea;
  background: #eef7ff;
  color: #1e73be;
}

.custom-crop-ratio input {
  box-sizing: border-box;
  width: 66px;
}

.ratio-error {
  color: #b42318;
  font-size: 13px;
}
</style>
