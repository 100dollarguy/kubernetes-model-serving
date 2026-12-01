FROM rayproject/ray:2.52.0-py312

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pyyaml

COPY model.joblib /app/model.joblib
COPY serve_app.py /app/serve_app.py
COPY serve_config.yaml /app/serve_config.yaml

EXPOSE 8000 8265 6379 10001

CMD ["serve", "run", "/app/serve_config.yaml"]
