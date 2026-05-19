import pytest
from fastapi.testclient import TestClient

from main import app, task_manager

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
    task = task_manager.create()
    task_manager.update(task.id, status="processing")

    resp = client.get(f"/api/download/{task.id}")
    assert resp.status_code == 400

    del task_manager._tasks[task.id]
