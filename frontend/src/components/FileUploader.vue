<template>
  <div class="file-uploader">
    <div
      :class="['drop-zone', { dragging: isDragging }]"
      @dragover.prevent="isDragging = true"
      @dragleave="isDragging = false"
      @drop.prevent="handleDrop"
      @click="triggerFileInput"
    >
      <input
        ref="fileInput"
        type="file"
        :accept="acceptStr"
        class="file-input"
        @change="handleFileSelect"
      />
      <template v-if="!selectedFile">
        <div class="drop-icon">+</div>
        <div class="drop-text">拖拽文件到此处，或点击选择文件</div>
        <div class="drop-hint">支持 {{ acceptExt.join('/') }} 格式，最大 20MB</div>
      </template>
      <template v-else>
        <div class="selected-name">{{ selectedFile.name }}</div>
        <div class="selected-size">{{ formatSize(selectedFile.size) }}</div>
      </template>
    </div>

    <button
      v-if="selectedFile"
      class="convert-btn"
      :disabled="disabled"
      @click="$emit('convert', selectedFile)"
    >
      {{ disabled ? '转换中...' : '开始转换' }}
    </button>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  conversionType: { type: String, required: true },
  disabled: { type: Boolean, default: false },
})
defineEmits(['convert'])

const fileInput = ref(null)
const selectedFile = ref(null)
const isDragging = ref(false)

const MAX_SIZE = 20 * 1024 * 1024  // 20MB

// 当 conversionType 变化时清空已选文件
watch(() => props.conversionType, () => {
  selectedFile.value = null
  if (fileInput.value) fileInput.value.value = ''
})

const acceptExt = computed(() => {
  const map = {
    'word-to-pdf': ['.docx', '.doc'],
    'pdf-to-word': ['.pdf'],
    'excel-to-pdf': ['.xlsx', '.xls'],
  }
  return map[props.conversionType] || []
})

const acceptStr = computed(() => acceptExt.value.join(','))

function triggerFileInput() {
  fileInput.value.click()
}

function validateFile(file) {
  const exts = acceptExt.value
  const name = file.name.toLowerCase()
  if (!exts.some(ext => name.endsWith(ext))) {
    alert(`请选择 ${exts.join('/')} 格式的文件`)
    return false
  }
  if (file.size > MAX_SIZE) {
    alert('文件大小超过 20MB 限制')
    return false
  }
  return true
}

function handleFileSelect(e) {
  const file = e.target.files[0]
  if (file && validateFile(file)) selectedFile.value = file
}

function handleDrop(e) {
  isDragging.value = false
  const file = e.dataTransfer.files[0]
  if (file && validateFile(file)) selectedFile.value = file
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}
</script>

<style scoped>
.file-uploader {
  margin-top: 24px;
}
.drop-zone {
  border: 2px dashed #ccc;
  border-radius: 12px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
}
.drop-zone:hover,
.drop-zone.dragging {
  border-color: #4a90d9;
  background: #f8fbff;
}
.file-input {
  display: none;
}
.drop-icon {
  font-size: 36px;
  color: #bbb;
  margin-bottom: 8px;
}
.drop-text {
  font-size: 14px;
  color: #666;
  margin-bottom: 4px;
}
.drop-hint {
  font-size: 12px;
  color: #aaa;
}
.selected-name {
  font-size: 16px;
  font-weight: 500;
  color: #333;
  margin-bottom: 4px;
}
.selected-size {
  font-size: 13px;
  color: #888;
}
.convert-btn {
  display: block;
  width: 100%;
  margin-top: 16px;
  padding: 14px;
  background: #4a90d9;
  color: #fff;
  border: none;
  border-radius: 10px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
  min-height: 48px;
}
.convert-btn:hover:not(:disabled) {
  background: #3a7bc8;
}
.convert-btn:disabled {
  background: #b0c4de;
  cursor: not-allowed;
}
</style>
