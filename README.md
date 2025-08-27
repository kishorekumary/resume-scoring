# Resume Appearance Scoring (FastAPI • RabbitMQ • Postgres • React)
## Prereqs
- Docker + Docker Compose
## Setup
1. Copy env: `cp .env.example .env` (edit if needed)
2. Build & run: `docker compose up --build`
3. Open UI: http://localhost:5173
4. Upload a PDF resume. Processing happens asynchronously; the table refreshes
every 3s.
### Services
- Postgres: localhost:5432
- RabbitMQ UI: http://localhost:15672 (guest/guest)
- mq-proxy API: http://localhost:8000/docs
- document-processor health: http://localhost:8001/health
## Architecture
- The **mq-proxy** receives uploads → stores file in `resumes_data` volume → DB
row → publishes message.
- The **document-processor** consumes `resumes.to_process` → computes appearance
18
score → updates DB.
- The **frontend** polls `/resumes` for status.
## Notes
- For demo, only PDFs are supported. Add DOCX via `python-docx` or server-side
conversion.
- Scoring heuristics are simple & explainable; tune weights in `scorer.py`.
- DB migrations are omitted; for prod use Alembic