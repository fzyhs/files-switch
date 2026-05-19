<template>
  <div class="convert-result">
    <div v-if="status === 'processing'" class="status-box">
      <div class="progress-bar">
        <div class="progress-fill"></div>
      </div>
      <p class="status-text">正在转换中，请稍候...</p>
    </div>

    <div v-else-if="status === 'completed'" class="status-box success">
      <p class="status-text">转换完成！</p>
      <a :href="downloadUrl" class="download-btn" download>下载文件</a>
    </div>

    <div v-else-if="status === 'failed'" class="status-box error">
      <p class="status-text">{{ error || '转换失败，请检查文件是否损坏' }}</p>
    </div>

    <button
      v-if="status === 'completed' || status === 'failed'"
      class="reset-btn"
      @click="$emit('reset')"
    >
      重新转换
    </button>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { getDownloadUrl } from '../api/converter.js'

const props = defineProps({
  taskId: { type: String, required: true },
  status: { type: String, required: true },
  error: { type: String, default: null },
})
defineEmits(['reset'])

const downloadUrl = computed(() => getDownloadUrl(props.taskId))
</script>

<style scoped>
.convert-result {
  margin-top: 24px;
}
.status-box {
  padding: 20px;
  border-radius: 10px;
  text-align: center;
  background: #f0f4f8;
}
.status-box.success {
  background: #e8f5e9;
}
.status-box.error {
  background: #fce4ec;
}
.status-text {
  font-size: 14px;
  color: #555;
  margin-bottom: 12px;
}
.progress-bar {
  height: 6px;
  background: #e0e0e0;
  border-radius: 3px;
  overflow: hidden;
  margin-bottom: 12px;
}
.progress-fill {
  height: 100%;
  width: 30%;
  background: #4a90d9;
  border-radius: 3px;
  animation: progress 2s ease-in-out infinite;
}
@keyframes progress {
  0% { width: 10%; margin-left: 0; }
  50% { width: 50%; margin-left: 25%; }
  100% { width: 10%; margin-left: 90%; }
}
.download-btn {
  display: inline-block;
  padding: 12px 32px;
  background: #4a90d9;
  color: #fff;
  border-radius: 10px;
  text-decoration: none;
  font-size: 15px;
  font-weight: 600;
  min-height: 48px;
  line-height: 24px;
  transition: background 0.2s;
}
.download-btn:hover {
  background: #3a7bc8;
}
.reset-btn {
  display: block;
  width: 100%;
  margin-top: 12px;
  padding: 12px;
  background: none;
  border: 2px solid #ddd;
  border-radius: 10px;
  font-size: 14px;
  color: #666;
  cursor: pointer;
  min-height: 48px;
  transition: border-color 0.2s;
}
.reset-btn:hover {
  border-color: #999;
}
</style>
