import os, json, threading
import pika
from uuid import UUID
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

def consumer_loop():
    creds = pika.PlainCredentials(os.getenv("RABBITMQ_USER"), os.getenv("RABBITMQ_PASS"))
    params = pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=creds,
        heartbeat=30,
        blocked_connection_timeout=300,
    )
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    queue = os.getenv("RABBITMQ_QUEUE", "resumes.to_process")
    channel.queue_declare(queue=queue, durable=True)
    channel.basic_qos(prefetch_count=1)

    logger.info(f" [*] Waiting for messages on {queue}")

    def handle(ch, method, properties, body):
        try:
            msg = json.loads(body.decode())
            resume_id_raw = msg["resume_id"]
            path = msg["path"]

            # If Resume.id is UUID in DB, convert:
            try:
                resume_pk = UUID(resume_id_raw)
            except Exception:
                # If your PK is int/str, adjust accordingly
                resume_pk = resume_id_raw

            logger.info(f"Processing {resume_pk} at {path}")

            # Mark processing
            with session_scope() as s:
                r = s.get(Resume, resume_pk)
                if not r:
                    logger.error("Resume not found, acking to drop")
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return
                r.status = JobStatus.processing

            # Run scoring (can raise)
            result = score_pdf(path)

            # Persist result
            with session_scope() as s:
                r = s.get(Resume, resume_pk)
                if r:
                    r.status = JobStatus.completed
                    r.score = float(result["score"])
                    r.details = result.get("breakdown")
            logger.info(f"Completed {resume_pk} score={result['score']}")

            # Exactly one ack on success
            ch.basic_ack(delivery_tag=method.delivery_tag)

        except Exception:
            logger.exception("Processing failed")
            # Mark failed (best-effort)
            try:
                with session_scope() as s:
                    r = s.get(Resume, resume_pk)  # may not exist if parse failed
                    if r:
                        r.status = JobStatus.failed
            except Exception:
                pass
            # Choose requeue policy:
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_consume(queue=queue, on_message_callback=handle, auto_ack=False)
    try:
        channel.start_consuming()
    finally:
        if channel.is_open:
            channel.close()
        if connection.is_open:
            connection.close()

@app.on_event("startup")
def start_consumer():
    t = threading.Thread(target=consumer_loop, daemon=True)
    t.start()