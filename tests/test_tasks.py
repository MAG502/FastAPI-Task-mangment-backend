from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from database import Base
from main import app, get_db
from models import Task

Test_DATABASE_URL = "sqlite:///./test_todo.db"

engine = create_engine(
    Test_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def clear_tasks():
    db = TestingSessionLocal()
    try:
        db.query(Task).delete()
        db.commit()
    finally:
        db.close()

def test_create_task():
    clear_tasks()
    
    res = client.post("/tasks", json={"title": "Test task", "description": "Test desc"})
    assert res.status_code == 201

    data = res.json()
    assert data["title"] == "Test task"
    assert data["description"] ==  "Test desc"
    assert data["completed"] is False
    assert "id" in data
    assert "created_at" in data

def test_get_tasks_list():
    clear_tasks()

    client.post("/tasks", json={"title": "A", "description": "d1"})
    client.post("/tasks", json={"title": "B", "description": "d2"})

    res = client.get("/tasks")
    assert res.status_code == 200
    
    data = res.json()
    assert isinstance(data, list)
    assert len(data) == 2

def test_get_task_by_id_not_found():
    clear_tasks()

    res = client.get("/tasks/9999")
    assert res.status_code == 404
    assert res.json()["detail"] == "Task not found"

def test_put_updata_task():
    clear_tasks()

    created = client.post("/tasks", json={"title": "Old", "description": "Old desc"}).json()
    task_id = created["id"]

    res = client.put(
        f"/tasks/{task_id}",
        json={"title": "New", "description": "New desc", "completed": True}
    )
    assert res.status_code == 200

    data = res.json()
    assert data["id"] == task_id
    assert data["title"] == "New"
    assert data["description"] == "New desc"

def test_patch_completed():
    clear_tasks()

    created = client.post("/tasks", json={"title": "Task", "description": " Desc"}).json()
    task_id = created["id"]

    res = client.patch(f"/tasks/{task_id}", json={"completed": True})
    assert res.status_code == 200
    assert res.json()["completed"] is True

def test_delete_task():
    clear_tasks()

    create = client.post("/tasks", json={"title": "Task", "description": "Desc"}).json()
    task_id = create["id"]

    res = client.delete(f"/tasks/{task_id}")
    assert res.status_code == 204

    res2 = client.get(f"/tasks/{task_id}")
    assert res2.status_code == 404