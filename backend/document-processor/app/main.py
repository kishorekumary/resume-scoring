import os, json, threading
import pika
from fastapi import FastAPI
from common.db import session_scope
from common.models import Resume, JobStatus
from .scorer import score_pdf
from .logging_conf import setup_logging
logger = setup_logging()
app = FastAPI(title="document-processor", version="1.0.0")
@app.get("/health")
def health():
    return {"status": "ok"}
# --- Consumer logic ---
def consumer_loop():
    creds = pika.PlainCredentials(os.getenv("RABBITMQ_USER"),os.getenv("RABBITMQ_PASS"))
    params = pika.ConnectionParameters(host=os.getenv("RABBITMQ_HOST","rabbitmq"), port=int(os.getenv("RABBITMQ_PORT", "5672")), credentials=creds)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    queue = os.getenv("RABBITMQ_QUEUE", "resumes.to_process")
    channel.queue_declare(queue=queue, durable=True)
    logger.info(f" [*] Waiting for messages on {queue}")
    def handle(ch, method, properties, body):
        try:
            msg = json.loads(body.decode())
            resume_id = msg["resume_id"]
            path = msg["path"]
            logger.info(f"Processing {resume_id} at {path}")
            with session_scope() as s:
                r = s.get(Resume, resume_id)
                if not r:
                    logger.error("Resume not found")
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return
                r.status = JobStatus.processing
                # scoring
            result = score_pdf(path)
            with session_scope() as s:
                r = s.get(Resume, resume_id)
                r.status = JobStatus.completed
                r.score = float(result["score"]) # type: ignore
                r.details = result["breakdown"]
            logger.info(f"Completed {resume_id} score={result['score']}")
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            logger.exception("Processing failed")
        try:
            with session_scope() as s:
                r = s.get(Resume, resume_id) # type: ignore
                if r:
                    r.status = JobStatus.failed
        except Exception:
            pass
        ch.basic_ack(delivery_tag=method.delivery_tag)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=queue, on_message_callback=handle)
    channel.start_consuming()
@app.on_event("startup")
def start_consumer():
    t = threading.Thread(target=consumer_loop, daemon=True)
    t.start()