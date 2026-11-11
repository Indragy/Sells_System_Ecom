# Imagem do Alfred para Cloudflare Containers (deploy/cloudflare/).
FROM mirror.gcr.io/library/python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY api/requirements.txt /app/api/requirements.txt
# O certificado (opcional) só existe durante o build — para redes com proxy próprio.
RUN --mount=type=secret,id=ca,required=false \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; \
    pip install --no-cache-dir -r /app/api/requirements.txt "uvicorn>=0.29"
COPY api /app/api
COPY src /app/src
COPY public /app/public
COPY data /app/data
COPY knowledge /app/knowledge
WORKDIR /app/api
EXPOSE 8080
CMD ["python", "-m", "uvicorn", "index:app", "--host", "0.0.0.0", "--port", "8080"]
