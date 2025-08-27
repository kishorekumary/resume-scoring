FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY document-processor/requirements.txt ./
RUN apt-get update && apt-get install -y poppler-utils && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir -r requirements.txt
COPY common /app/common
COPY document-processor/app /app/app
EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]