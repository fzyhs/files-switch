# 文件格式转换工具 - 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个文件格式转换 Web 应用，支持 Word→PDF、PDF→Word、Excel→PDF，响应式设计兼容移动端。

**Architecture:** Vue 3 前端通过 REST API 与 FastAPI 后端通信。后端用 LibreOffice headless 处理 Office→PDF，用 pdf2docx 处理 PDF→Word。采用异步任务模型，前端轮询转换进度。

**Tech Stack:** Python 3.10+, FastAPI, python-multipart, pdf2docx, LibreOffice, Vue 3, Vite, Axios

---

## 文件结构

```
files-switch/
├── backend/
│   ├── main.py              # FastAPI 应用，CORS，路由
│   ├── converter.py         # 转换逻辑（LibreOffice + pdf2docx）
│   ├── tasks.py             # 内存任务管理器
│   ├── config.py            # 配置常量
│   ├── requirements.txt     # Python 依赖
│   ├── uploads/             # 临时文件目录（gitignore）
│   └── tests/
│       ├── __init__.py
│       ├── test_converter.py
│       ├── test_tasks.py
│       └── test_api.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.js
│       ├── App.vue
│       ├── api/
│       │   └── converter.js
│       └── components/
│           ├── FormatSelector.vue
│           ├── FileUploader.vue
│           └── ConvertResult.vue
└── docs/
```

---

### Task 1: 后端项目脚手架

**Files:**
- Create: `backend/config.py`
- Create: `backend/requirements.txt`
- Create: `backend/uploads/.gitkeep`
- Create: `backend/tests/__init__.py`

- [ ] **Step 1: 创建后端目录结构**

```bash
mkdir -p backend/uploads backend/tests
touch backend/uploads/.gitkeep backend/tests/__init__.py
```

- [ ] **Step 2: 创建 requirements.txt**

Create `backend/requirements.txt`:

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
python-multipart==0.0.9
pdf2docx==0.5.6
pytest==8.3.0
httpx==0.27.0
```

- [ ] **Step 3: 创建 config.py**

Create `backend/config.py`:

```python
import os

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
CLEANUP_INTERVAL = 3600  # 1 小时

ALLOWED_CONVERSIONS = {
    "word-to-pdf": {"input_ext": ".docx", "output_ext": ".pdf"},
    "pdf-to-word": {"input_ext": ".pdf", "output_ext": ".docx"},
    "excel-to-pdf": {"input_ext": ".xlsx", "output_ext": ".pdf"},
}

if os.name == "nt":
    _default_lo = r"C:\Program Files\LibreOffice\program\soffice.exe"
else:
    _default_lo = "soffice"

LIBREOFFICE_PATH = os.environ.get("LIBREOFFICE_PATH", _default_lo)
```

- [ ] **Step 4: 安装 Python 依赖**

```bash
cd backend && pip install -r requirements.txt
```

Expected: 所有依赖成功安装

- [ ] **Step 5: Commit**

```bash
git add backend/
git commit -m "chore: 后端项目脚手架"
```

---

### Task 2: 转换器模块（格式校验 + 转换逻辑）

**Files:**
- Create: `backend/converter.py`
- Create: `backend/tests/test_converter.py`

- [ ] **Step 1: 编写格式校验测试**

Create `backend/tests/test_converter.py`:

```python
import pytest
from converter import validate_file, ConversionError


def test_validate_word_to_pdf_accepts_docx():
    assert validate_file("test.docx", "word-to-pdf") == ".pdf"


def test_validate_word_to_pdf_rejects_pdf():
    with pytest.raises(ConversionError, match="文件格式不匹配"):
        validate_file("test.pdf", "word-to-pdf")


def test_validate_pdf_to_word_accepts_pdf():
    assert validate_file("test.pdf", "pdf-to-word") == ".docx"


def test_validate_pdf_to_word_rejects_docx():
    with pytest.raises(ConversionError, match="文件格式不匹配"):
        validate_file("test.docx", "pdf-to-word")


def test_validate_excel_to_pdf_accepts_xlsx():
    assert validate_file("report.xlsx", "excel-to-pdf") == ".pdf"


def test_validate_excel_to_pdf_rejects_xls():
    with pytest.raises(ConversionError, match="文件格式不匹配"):
        validate_file("report.xls", "excel-to-pdf")


def test_validate_rejects_unknown_conversion():
    with pytest.raises(ConversionError, match="不支持的转换类型"):
        validate_file("test.txt", "txt-to-pdf")


def test_validate_is_case_insensitive():
    assert validate_file("TEST.DOCX", "word-to-pdf") == ".pdf"
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_converter.py -v
```

Expected: FAIL — `converter` 模块不存在

- [ ] **Step 3: 实现转换器模块**

Create `backend/converter.py`:

```python
import os
import subprocess

from pdf2docx import Converter

from config import ALLOWED_CONVERSIONS, LIBREOFFICE_PATH


class ConversionError(Exception):
    pass


def validate_file(filename: str, conversion_type: str) -> str:
    """校验文件扩展名是否匹配转换类型，返回输出扩展名。"""
    if conversion_type not in ALLOWED_CONVERSIONS:
        raise ConversionError(f"不支持的转换类型: {conversion_type}")

    config = ALLOWED_CONVERSIONS[conversion_type]
    ext = os.path.splitext(filename)[1].lower()
    if ext != config["input_ext"]:
        raise ConversionError(
            f"文件格式不匹配，需要 {config['input_ext']} 格式的文件"
        )
    return config["output_ext"]


def convert_libreoffice(input_path: str, output_dir: str) -> str:
    """使用 LibreOffice headless 转换为 PDF。"""
    cmd = [
        LIBREOFFICE_PATH,
        "--headless",
        "--convert-to", "pdf",
        "--outdir", output_dir,
        input_path,
    ]
    result = subprocess.run(cmd, capture_output=True, timeout=120)
    if result.returncode != 0:
        raise ConversionError(
            f"LibreOffice 转换失败: {result.stderr.decode(errors='replace')}"
        )

    output_name = os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
    output_path = os.path.join(output_dir, output_name)
    if not os.path.exists(output_path):
        raise ConversionError("转换输出文件未找到")
    return output_path


def convert_pdf_to_word(input_path: str, output_dir: str) -> str:
    """使用 pdf2docx 将 PDF 转换为 Word。"""
    output_name = os.path.splitext(os.path.basename(input_path))[0] + ".docx"
    output_path = os.path.join(output_dir, output_name)

    cv = Converter(input_path)
    cv.convert(output_path)
    cv.close()

    if not os.path.exists(output_path):
        raise ConversionError("PDF 转 Word 失败")
    return output_path


def convert(input_path: str, output_dir: str, conversion_type: str) -> str:
    """转换调度器：根据类型调用对应的转换引擎。"""
    if conversion_type in ("word-to-pdf", "excel-to-pdf"):
        return convert_libreoffice(input_path, output_dir)
    elif conversion_type == "pdf-to-word":
        return convert_pdf_to_word(input_path, output_dir)
    else:
        raise ConversionError(f"不支持的转换类型: {conversion_type}")
```

- [ ] **Step 4: 运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_converter.py -v
```

Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add backend/converter.py backend/tests/test_converter.py
git commit -m "feat: 转换器模块 - 格式校验与转换逻辑"
```

---

### Task 3: 任务管理器

**Files:**
- Create: `backend/tasks.py`
- Create: `backend/tests/test_tasks.py`

- [ ] **Step 1: 编写任务管理器测试**

Create `backend/tests/test_tasks.py`:

```python
import time

from tasks import TaskManager


def test_create_task():
    tm = TaskManager()
    task = tm.create()
    assert task.id
    assert task.status == "pending"


def test_get_task():
    tm = TaskManager()
    task = tm.create()
    fetched = tm.get(task.id)
    assert fetched is task


def test_get_nonexistent_task():
    tm = TaskManager()
    assert tm.get("no-such-id") is None


def test_update_task():
    tm = TaskManager()
    task = tm.create()
    tm.update(task.id, status="processing")
    assert task.status == "processing"


def test_update_multiple_fields():
    tm = TaskManager()
    task = tm.create()
    tm.update(task.id, status="completed", output_path="/tmp/out.pdf", output_filename="out.pdf")
    assert task.status == "completed"
    assert task.output_path == "/tmp/out.pdf"
    assert task.output_filename == "out.pdf"


def test_cleanup_removes_old_tasks():
    tm = TaskManager()
    task = tm.create()
    task.created_at = time.time() - 7200  # 2 小时前
    tm.cleanup(3600)
    assert tm.get(task.id) is None


def test_cleanup_keeps_recent_tasks():
    tm = TaskManager()
    task = tm.create()
    tm.cleanup(3600)
    assert tm.get(task.id) is not None
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_tasks.py -v
```

Expected: FAIL — `tasks` 模块不存在

- [ ] **Step 3: 实现任务管理器**

Create `backend/tasks.py`:

```python
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Task:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "pending"
    input_path: Optional[str] = None
    output_path: Optional[str] = None
    output_filename: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    error: Optional[str] = None


class TaskManager:
    def __init__(self):
        self._tasks: dict[str, Task] = {}

    def create(self) -> Task:
        task = Task()
        self._tasks[task.id] = task
        return task

    def get(self, task_id: str) -> Optional[Task]:
        return self._tasks.get(task_id)

    def update(self, task_id: str, **kwargs):
        task = self._tasks.get(task_id)
        if task:
            for key, value in kwargs.items():
                setattr(task, key, value)

    def cleanup(self, max_age: float):
        """移除超过 max_age 秒的任务。"""
        now = time.time()
        to_remove = [
            tid for tid, t in self._tasks.items()
            if now - t.created_at > max_age
        ]
        for tid in to_remove:
            task = self._tasks[tid]
            if task.input_path:
                _safe_remove(task.input_path)
            if task.output_path:
                _safe_remove(task.output_path)
            del self._tasks[tid]


def _safe_remove(path: str):
    try:
        import os
        os.remove(path)
    except OSError:
        pass
```

- [ ] **Step 4: 运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_tasks.py -v
```

Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add backend/tasks.py backend/tests/test_tasks.py
git commit -m "feat: 任务管理器 - 创建、查询、更新、清理"
```

---

### Task 4: API 路由

**Files:**
- Create: `backend/main.py`
- Create: `backend/tests/test_api.py`

- [ ] **Step 1: 编写 API 测试**

Create `backend/tests/test_api.py`:

```python
import os

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_convert_rejects_wrong_format():
    resp = client.post(
        "/api/convert",
        data={"conversion_type": "word-to-pdf"},
        files={"file": ("test.pdf", b"fake pdf content", "application/pdf")},
    )
    assert resp.status_code == 400
    assert "格式不匹配" in resp.json()["detail"]


def test_convert_rejects_unknown_type():
    resp = client.post(
        "/api/convert",
        data={"conversion_type": "txt-to-pdf"},
        files={"file": ("test.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400


def test_status_not_found():
    resp = client.get("/api/status/nonexistent-id")
    assert resp.status_code == 404


def test_download_not_found():
    resp = client.get("/api/download/nonexistent-id")
    assert resp.status_code == 404


def test_download_incomplete_task():
    """未完成的任务不能下载。"""
    from tasks import TaskManager
    from main import task_manager

    task = task_manager.create()
    task_manager.update(task.id, status="processing")

    resp = client.get(f"/api/download/{task.id}")
    assert resp.status_code == 400

    # 清理
    del task_manager._tasks[task.id]
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd backend && python -m pytest tests/test_api.py -v
```

Expected: FAIL — `main` 模块不存在

- [ ] **Step 3: 实现 FastAPI 应用**

Create `backend/main.py`:

```python
import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from config import CLEANUP_INTERVAL, MAX_FILE_SIZE, UPLOAD_DIR
from converter import ConversionError, convert, validate_file
from tasks import TaskManager

task_manager = TaskManager()


@asynccontextmanager
async def app_lifespan(app: FastAPI):
    cleanup_task = asyncio.create_task(cleanup_loop())
    yield
    cleanup_task.cancel()


app = FastAPI(title="文件格式转换工具", lifespan=app_lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(UPLOAD_DIR, exist_ok=True)


async def cleanup_loop():
    while True:
        await asyncio.sleep(CLEANUP_INTERVAL)
        task_manager.cleanup(CLEANUP_INTERVAL)


@app.post("/api/convert")
async def convert_file(
    file: UploadFile = File(...),
    conversion_type: str = Form(...),
):
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "文件超过 20MB 限制")

    try:
        output_ext = validate_file(file.filename, conversion_type)
    except ConversionError as e:
        raise HTTPException(400, str(e))

    task = task_manager.create()

    ext = os.path.splitext(file.filename)[1]
    input_path = os.path.join(UPLOAD_DIR, f"{task.id}_input{ext}")
    with open(input_path, "wb") as f:
        f.write(content)

    task_manager.update(task.id, status="processing", input_path=input_path)

    asyncio.create_task(
        _run_conversion(task.id, input_path, conversion_type, file.filename, output_ext)
    )

    return {"task_id": task.id}


async def _run_conversion(
    task_id: str, input_path: str, conversion_type: str, original_name: str, output_ext: str
):
    try:
        output_path = convert(input_path, UPLOAD_DIR, conversion_type)
        output_filename = os.path.splitext(original_name)[0] + output_ext
        task_manager.update(
            task_id,
            status="completed",
            output_path=output_path,
            output_filename=output_filename,
        )
    except Exception as e:
        task_manager.update(task_id, status="failed", error=str(e))


@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    task = task_manager.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")
    return {"status": task.status, "error": task.error}


@app.get("/api/download/{task_id}")
async def download(task_id: str):
    task = task_manager.get(task_id)
    if not task:
        raise HTTPException(404, "任务不存在")
    if task.status != "completed":
        raise HTTPException(400, "文件尚未转换完成")
    if not task.output_path or not os.path.exists(task.output_path):
        raise HTTPException(404, "文件已被清理")
    return FileResponse(task.output_path, filename=task.output_filename)
```

- [ ] **Step 4: 运行测试确认通过**

```bash
cd backend && python -m pytest tests/test_api.py -v
```

Expected: 5 passed

- [ ] **Step 5: 运行全部测试**

```bash
cd backend && python -m pytest tests/ -v
```

Expected: 全部通过

- [ ] **Step 6: Commit**

```bash
git add backend/main.py backend/tests/test_api.py
git commit -m "feat: FastAPI 路由 - 上传、状态查询、下载"
```

---

### Task 5: 前端项目搭建

**Files:**
- Create: `frontend/index.html`
- Create: `frontend/package.json`
- Create: `frontend/vite.config.js`
- Create: `frontend/src/main.js`

- [ ] **Step 1: 创建前端目录结构**

```bash
mkdir -p frontend/src/api frontend/src/components
```

- [ ] **Step 2: 创建 package.json**

Create `frontend/package.json`:

```json
{
  "name": "files-switch-frontend",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.4.0",
    "axios": "^1.7.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.0",
    "vite": "^5.0.0"
  }
}
```

- [ ] **Step 3: 创建 vite.config.js**

Create `frontend/vite.config.js`:

```javascript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
})
```

- [ ] **Step 4: 创建 index.html**

Create `frontend/index.html`:

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>文件格式转换工具</title>
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

- [ ] **Step 5: 创建 main.js**

Create `frontend/src/main.js`:

```javascript
import { createApp } from 'vue'
import App from './App.vue'

createApp(App).mount('#app')
```

- [ ] **Step 6: 安装前端依赖**

```bash
cd frontend && npm install
```

Expected: 依赖安装成功，生成 `node_modules/` 和 `package-lock.json`

- [ ] **Step 7: Commit**

```bash
git add frontend/ !frontend/node_modules
git commit -m "chore: 前端项目脚手架 (Vue 3 + Vite)"
```

---

### Task 6: 前端 API 模块

**Files:**
- Create: `frontend/src/api/converter.js`

- [ ] **Step 1: 创建 API 调用模块**

Create `frontend/src/api/converter.js`:

```javascript
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export async function startConversion(file, conversionType) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('conversion_type', conversionType)
  const { data } = await api.post('/convert', formData)
  return data.task_id
}

export async function getStatus(taskId) {
  const { data } = await api.get(`/status/${taskId}`)
  return data
}

export function getDownloadUrl(taskId) {
  return `/api/download/${taskId}`
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/api/converter.js
git commit -m "feat: 前端 API 调用模块"
```

---

### Task 7: 格式选择组件

**Files:**
- Create: `frontend/src/components/FormatSelector.vue`

- [ ] **Step 1: 创建 FormatSelector 组件**

Create `frontend/src/components/FormatSelector.vue`:

```vue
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
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/FormatSelector.vue
git commit -m "feat: 格式选择组件"
```

---

### Task 8: 文件上传组件

**Files:**
- Create: `frontend/src/components/FileUploader.vue`

- [ ] **Step 1: 创建 FileUploader 组件**

Create `frontend/src/components/FileUploader.vue`:

```vue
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
        :accept="acceptExt"
        class="file-input"
        @change="handleFileSelect"
      />
      <template v-if="!selectedFile">
        <div class="drop-icon">+</div>
        <div class="drop-text">拖拽文件到此处，或点击选择文件</div>
        <div class="drop-hint">支持 {{ acceptExt }} 格式，最大 20MB</div>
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
import { ref, computed } from 'vue'

const props = defineProps({
  conversionType: { type: String, required: true },
  disabled: { type: Boolean, default: false },
})
defineEmits(['convert'])

const fileInput = ref(null)
const selectedFile = ref(null)
const isDragging = ref(false)

const acceptExt = computed(() => {
  const map = {
    'word-to-pdf': '.docx',
    'pdf-to-word': '.pdf',
    'excel-to-pdf': '.xlsx',
  }
  return map[props.conversionType] || ''
})

function triggerFileInput() {
  fileInput.value.click()
}

function handleFileSelect(e) {
  const file = e.target.files[0]
  if (file) selectedFile.value = file
}

function handleDrop(e) {
  isDragging.value = false
  const file = e.dataTransfer.files[0]
  if (file) selectedFile.value = file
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
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/FileUploader.vue
git commit -m "feat: 文件上传组件（拖拽 + 点击）"
```

---

### Task 9: 转换结果组件

**Files:**
- Create: `frontend/src/components/ConvertResult.vue`

- [ ] **Step 1: 创建 ConvertResult 组件**

Create `frontend/src/components/ConvertResult.vue`:

```vue
<template>
  <div class="convert-result">
    <!-- 处理中 -->
    <div v-if="status === 'processing'" class="status-box">
      <div class="progress-bar">
        <div class="progress-fill"></div>
      </div>
      <p class="status-text">正在转换中，请稍候...</p>
    </div>

    <!-- 转换完成 -->
    <div v-else-if="status === 'completed'" class="status-box success">
      <p class="status-text">转换完成！</p>
      <a
        :href="downloadUrl"
        class="download-btn"
        download
      >下载文件</a>
    </div>

    <!-- 转换失败 -->
    <div v-else-if="status === 'failed'" class="status-box error">
      <p class="status-text">{{ error || '转换失败，请检查文件是否损坏' }}</p>
    </div>

    <!-- 重新转换 -->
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
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/ConvertResult.vue
git commit -m "feat: 转换结果组件（进度、下载、重试）"
```

---

### Task 10: 主页面组装

**Files:**
- Create: `frontend/src/App.vue`

- [ ] **Step 1: 创建 App.vue**

Create `frontend/src/App.vue`:

```vue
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
import { ref } from 'vue'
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
  pollTimer = setInterval(async () => {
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

/* 移动端适配 */
@media (max-width: 480px) {
  .app {
    padding: 24px 16px;
  }

  header h1 {
    font-size: 22px;
  }

  .format-card {
    flex: 1 1 100%;
  }
}
</style>
```

- [ ] **Step 2: 验证前端构建**

```bash
cd frontend && npm run build
```

Expected: 构建成功，生成 `dist/` 目录

- [ ] **Step 3: Commit**

```bash
git add frontend/src/App.vue
git commit -m "feat: 主页面 - 组件组装与状态管理"
```

---

### Task 11: 端到端验证

**Files:**
- Modify: `backend/main.py` (确认无需修改)

- [ ] **Step 1: 运行全部后端测试**

```bash
cd backend && python -m pytest tests/ -v
```

Expected: 全部通过

- [ ] **Step 2: 启动后端服务**

```bash
cd backend && uvicorn main:app --reload --port 8000
```

Expected: 服务在 http://localhost:8000 启动

- [ ] **Step 3: 启动前端开发服务器（新终端）**

```bash
cd frontend && npm run dev
```

Expected: 服务在 http://localhost:5173 启动

- [ ] **Step 4: 浏览器手动测试**

打开 http://localhost:5173，验证：
1. 格式选择卡片可点击
2. 上传区域显示正确的文件类型限制
3. 上传文件后可点击"开始转换"
4. 转换进度显示
5. 转换完成后可下载

- [ ] **Step 5: 手机测试**

用手机浏览器访问 `http://<电脑IP>:5173`，验证：
1. 页面自适应手机屏幕
2. 按钮和触摸区域足够大
3. 格式选择卡片纵向排列

- [ ] **Step 6: Final commit**

```bash
git add -A
git commit -m "chore: 端到端验证通过"
```
