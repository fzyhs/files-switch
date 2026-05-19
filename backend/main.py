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
