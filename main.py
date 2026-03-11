from fastapi import FastAPI, Depends, status, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import asc, desc
from typing import List
from models import Task
from schemas import TaskResponse, TaskCreate, TaskUpdate, TaskPatchCompleted
from fastapi.middleware.cors import CORSMiddleware

from database import Base, engine, SessionLocal
import models

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/tasks", response_model=List[TaskResponse])
def get_tasks(
    db: Session = Depends(get_db),
    sort: str = Query("newest", description="newest, oldest, title_asc, title_desc"),
    skip: int = Query(0, ge=0),
    limit : int = Query(20, ge=1, le=100),
):
    query = db.query(Task)
    if sort == "newest":
        query = query.order_by(desc(Task.created_at))
    elif sort == "oldest":
        query = query.order_by(asc(Task.created_at))
    elif sort == "title_asc":
        query = query.order_by(asc(Task.title))
    elif sort == "title_desc":
        query= query.order_by(desc(Task.title))
    else:
        raise HTTPException(status_code=400, detail="Invalid sort option")
    
    return query.all()

@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def creat_task(payload: TaskCreate, db: Session = Depends(get_db)):
    
    task = Task(
        title=payload.title,
        description=payload.description
    )

    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@app.get("/tasks/{id}", response_model=TaskResponse)
def get_task(id:int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == id).first()

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task

@app.put("/tasks/{id}", response_model=TaskResponse)
def update_task(id: int, payload: TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task.title = payload.title
    task.description = payload.description

    db.commit()
    db.refresh(task)

    return task

@app.patch("/tasks/{id}", response_model=TaskResponse)
def update_status(id: int, payload: TaskPatchCompleted, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    task.completed = payload.completed

    db.commit()
    db.refresh(task)
    return task

@app.delete("/tasks/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return None