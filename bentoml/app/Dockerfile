FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY service.py .
COPY model.joblib .

EXPOSE 3000

CMD ["bentoml", "serve", "service:BreastCancerClassifier", "--host", "0.0.0.0", "--port", "3000"]
