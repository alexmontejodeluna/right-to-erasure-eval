# The desk that receives the requests. Mount the folder with company.db and register.jsonl in /data, and keep ERASURE_KEY somewhere else.
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY data_spec ./data_spec
COPY data ./data
RUN pip install --no-cache-dir -e ".[serve]" && useradd --create-home app && mkdir /data && chown app /data
USER app

ENV ERASURE_DATABASE=/data/company.db ERASURE_REGISTER=/data/register.jsonl
EXPOSE 8095
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8095/health')"
CMD ["uvicorn", "erasure.service:from_environment", "--factory", "--host", "0.0.0.0", "--port", "8095"]
