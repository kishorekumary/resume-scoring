import os
import json
from pathlib import Path
import pika
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from common.db import engine, session_scope
from common.models import Base, Resume, JobStatus
from common.schemas import ResumeOut
from .logging_conf import setup_logging
logger = setup_logging()
app = FastAPI(title="mq-proxy", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# --- bootstrapping DB ---
Base.metadata.create_all(bind=engine)
# --- RabbitMQ channel factory ---
7
def get_channel():
    creds = pika.PlainCredentials(os.getenv("RABBITMQ_USER"),
    os.getenv("RABBITMQ_PASS"))
    params = pika.ConnectionParameters(host=os.getenv("RABBITMQ_HOST",
    "rabbitmq"), port=int(os.getenv("RABBITMQ_PORT", "5672")), credentials=creds)
    conn = pika.BlockingConnection(params)
    ch = conn.channel()
    q = os.getenv("RABBITMQ_QUEUE", "resumes.to_process")
    ch.queue_declare(queue=q, durable=True)
    return conn, ch, q
@app.get("/health")
def health():
    return {"status": "ok"}
@app.post("/resumes", response_model=ResumeOut)
async def upload_resume(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF resumes are supported in this starter.")
    upload_dir = Path(os.getenv("UPLOAD_DIR", "/data/uploads"))
    upload_dir.mkdir(parents=True, exist_ok=True)
    target = upload_dir / file.filename
    # ensure unique filename
    i = 1
    base = target.stem
    while target.exists():
        target = upload_dir / f"{base}_{i}.pdf"
        i += 1
    content = await file.read()
    target.write_bytes(content)
    # DB row
    with session_scope() as s:
        resume = Resume(filename=target.name, path=str(target),
        status=JobStatus.queued)
        s.add(resume)
        s.flush()
        resume_id = str(resume.id)
    # publish message
    payload = {"resume_id": resume_id, "path": str(target)}
    try:
        conn, ch, q = get_channel()
        ch.basic_publish(
        exchange="",
        routing_key=q,
        body=json.dumps(payload).encode(),
        properties=pika.BasicProperties(delivery_mode=2), # persistent
        )
        ch.close(); conn.close()
    except Exception as e:
        logger.exception("Publish failed")
        # mark failed
        with session_scope() as s:
            r = s.get(Resume, resume_id)
            if r:
                r.status = JobStatus.failed
        raise HTTPException(status_code=500, detail=f"Queue publish failed: {e}")
    
    with session_scope() as s:
        r = s.get(Resume, resume_id)
        return ResumeOut.model_validate(r)
@app.get("/resumes/{resume_id}", response_model=ResumeOut)
async def get_resume(resume_id: str):
    with session_scope() as s:
        r = s.get(Resume, resume_id)
        if not r:
            raise HTTPException(status_code=404, detail="Not found")
        return ResumeOut.model_validate(r)
@app.get("/resumes")
async def list_resumes(limit: int = 50, offset: int = 0):
    with session_scope() as s:
        items = s.query(Resume).order_by(Resume.created_at.desc()).offset(offset).limit(limit).all()
        return [ResumeOut.model_validate(i).model_dump() for i in items]