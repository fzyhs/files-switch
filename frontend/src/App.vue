<template>
  <div class="app">
    <header>
      <h1>文件格式转换</h1>
      <p>选择格式，上传文件，一键转换</p>
    </header>

    <main>
      <FormatSelector v-model="conversionType" />

      <FileUploader
        v-if="conversionType"
        :conversion-type="conversionType"
        :disabled="isConverting"
        @convert="handleConvert"
      />

      <div v-if="isConverting && !taskId" class="status-box" style="margin-top: 24px;">
        <div class="upload-spinner"></div>
        <p class="upload-text">正在上传文件...</p>
      </div>

      <ConvertResult
        v-if="taskId"
        :task-id="taskId"
        :status="taskStatus"
        :error="taskError"
        @reset="reset"
      />
    </main>
  </div>
</template>

<script setup>
import { ref, onBeforeUnmount } from 'vue'
import FormatSelector from './components/FormatSelector.vue'
import FileUploader from './components/FileUploader.vue'
import ConvertResult from './components/ConvertResult.vue'
import { startConversion, getStatus } from './api/converter.js'

const conversionType = ref('')
const taskId = ref(null)
const taskStatus = ref('idle')
const taskError = ref(null)
const isConverting = ref(false)

let pollTimer = null

onBeforeUnmount(() => {
  if (pollTimer) clearInterval(pollTimer)
})

async function handleConvert(file) {
  isConverting.value = true
  taskStatus.value = 'uploading'
  taskError.value = null

  try {
    const id = await startConversion(file, conversionType.value)
    taskId.value = id
    taskStatus.value = 'processing'
    startPolling(id)
  } catch (err) {
    taskError.value = err.response?.data?.detail || '上传失败，请重试'
    taskStatus.value = 'failed'
    isConverting.value = false
  }
}

function startPolling(id) {
  let attempts = 0
  const maxAttempts = 150  // 150 * 2s = 5 分钟

  pollTimer = setInterval(async () => {
    attempts++
    if (attempts > maxAttempts) {
      clearInterval(pollTimer)
      taskError.value = '转换超时，请重试'
      taskStatus.value = 'failed'
      isConverting.value = false
      return
    }

    try {
      const result = await getStatus(id)
      taskStatus.value = result.status
      if (result.error) taskError.value = result.error

      if (result.status === 'completed' || result.status === 'failed') {
        clearInterval(pollTimer)
        isConverting.value = false
      }
    } catch {
      clearInterval(pollTimer)
      taskError.value = '网络异常，请重试'
      taskStatus.value = 'failed'
      isConverting.value = false
    }
  }, 2000)
}

function reset() {
  if (pollTimer) clearInterval(pollTimer)
  taskId.value = null
  taskStatus.value = 'idle'
  taskError.value = null
  isConverting.value = false
}
</script>

<style>
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background: #f5f7fa;
  color: #333;
  min-height: 100vh;
}
.app {
  max-width: 560px;
  margin: 0 auto;
  padding: 40px 20px;
}
header {
  text-align: center;
  margin-bottom: 32px;
}
header h1 {
  font-size: 26px;
  font-weight: 700;
  color: #1a1a1a;
  margin-bottom: 8px;
}
header p {
  font-size: 14px;
  color: #888;
}
main {
  display: flex;
  flex-direction: column;
}
@media (max-width: 480px) {
  .app {
    padding: 24px 16px;
  }
  header h1 {
    font-size: 22px;
  }
}
.status-box {
  padding: 20px;
  border-radius: 10px;
  text-align: center;
  background: #f0f4f8;
}
.upload-spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #e0e0e0;
  border-top-color: #4a90d9;
  border-radius: 50%;
  margin: 0 auto 12px;
  animation: spin 0.8s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
.upload-text {
  font-size: 14px;
  color: #555;
}
</style>
