FROM python:3.12-slim

WORKDIR /app

RUN pip install pdm

COPY pyproject.toml pdm.lock README.md ./
COPY src ./src

RUN pdm install --prod

CMD ["pdm", "run", "python", "-m", "user_backend"]