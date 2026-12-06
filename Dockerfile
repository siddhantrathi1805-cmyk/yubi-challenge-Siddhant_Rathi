# Pinned base image; runtime is pure stdlib, test deps pinned in requirements.txt
FROM python:3.12.7-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=0 \
    PYTHONPATH=/app/src \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY src ./src
COPY tests ./tests
COPY data ./data

# 1) full invariant test suite, 2) end-to-end benchmark on sample data
CMD ["sh", "-c", "python -m pytest && python -m mm"]
