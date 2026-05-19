import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from config import CLEANUP_INTERVAL, MAX_FILE_SIZE, UPLOAD_DIR
from converter import ConversionError, convert, validate_file
from tasks import TaskManager


def sanitize_filename(filename: str) -> str:
    """只保留文件名部分，移除路径分隔符。"""
    if not filename:
        return "unnamed"
    # 只取最后一段（处理 / 和 \）
    name = filename.replace("\\", "/").split("/")[-1]
    # 移除开头和结尾的点和空格
    name = name.strip(". ")
    return name or "unnamed"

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
    safe_filename = sanitize_filename(file.filename)

    # 流式读取文件内容，检查大小
    chunks = []
    total_size = 0
    while True:
        chunk = await file.read(1024 * 1024)  # 1MB chunks
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > MAX_FILE_SIZE:
            raise HTTPException(400, "文件超过 20MB 限制")
        chunks.append(chunk)
    content = b"".join(chunks)

    try:
        output_ext = validate_file(safe_filename, conversion_type)
    except ConversionError as e:
        raise HTTPException(400, str(e))

    task = task_manager.create()

    ext = os.path.splitext(safe_filename)[1]
    input_path = os.path.join(UPLOAD_DIR, f"{task.id}_input{ext}")
    with open(input_path, "wb") as f:
        f.write(content)

    task_manager.update(task.id, status="processing", input_path=input_path)

    asyncio.create_task(
        _run_conversion(task.id, input_path, conversion_type, safe_filename, output_ext)
    )

    return {"task_id": task.id}


async def _run_conversion(
    task_id: str, input_path: str, conversion_type: str, original_name: str, output_ext: str
):
    try:
        output_path = await asyncio.to_thread(convert, input_path, UPLOAD_DIR, conversion_type)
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
    real_output = os.path.realpath(task.output_path)
    real_upload = os.path.realpath(UPLOAD_DIR)
    if not real_output.startswith(real_upload + os.sep) and real_output != real_upload:
        raise HTTPException(403, "非法文件路径")
    return FileResponse(task.output_path, filename=task.output_filename)
