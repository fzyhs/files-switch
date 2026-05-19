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
