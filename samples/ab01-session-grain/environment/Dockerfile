FROM python:3.11-slim

RUN pip install --no-cache-dir \
    pandas==2.2.3 \
    numpy==1.26.4 \
    scipy==1.14.1

WORKDIR /workspace

COPY data /tmp/task-data
RUN python3 /tmp/task-data/setup.py && rm -rf /tmp/task-data

RUN for d in /root/.gemini /root/.claude /root/.codex /root/.goose; do mkdir -p "$d/skills"; done
