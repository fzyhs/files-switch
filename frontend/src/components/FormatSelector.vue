<template>
  <div class="format-selector">
    <div
      v-for="option in options"
      :key="option.value"
      :class="['format-card', { active: modelValue === option.value }]"
      @click="$emit('update:modelValue', option.value)"
    >
      <span class="format-from">{{ option.from }}</span>
      <span class="format-arrow">&rarr;</span>
      <span class="format-to">{{ option.to }}</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: String,
})
defineEmits(['update:modelValue'])

const options = [
  { value: 'word-to-pdf', from: 'Word', to: 'PDF' },
  { value: 'pdf-to-word', from: 'PDF', to: 'Word' },
  { value: 'excel-to-pdf', from: 'Excel', to: 'PDF' },
]
</script>

<style scoped>
.format-selector {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  justify-content: center;
}
.format-card {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 20px;
  border: 2px solid #e0e0e0;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
  min-height: 48px;
  user-select: none;
}
.format-card:hover {
  border-color: #4a90d9;
  box-shadow: 0 2px 8px rgba(74, 144, 217, 0.15);
}
.format-card.active {
  border-color: #4a90d9;
  background: #e8f0fe;
}
.format-from,
.format-to {
  font-size: 14px;
  font-weight: 600;
  color: #333;
}
.format-arrow {
  font-size: 16px;
  color: #999;
}
</style>
