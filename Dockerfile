# frontend: Vue/Vite build -> /service/static (vite outDir is ../service/static)
# uses the committed src/api/api.ts, no backend needed at build time
FROM oven/bun:1 AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/bun.lock ./
RUN bun install --frozen-lockfile
COPY frontend/ ./
RUN bun --bun run build

FROM ubuntu:26.10

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /uv
# Download the latest installer
ADD https://astral.sh/uv/install.sh uv-installer.sh

# Run the installer then remove it
RUN sh uv-installer.sh && rm uv-installer.sh

# Ensure the installed binary is on the `PATH`
ENV PATH="/root/.local/bin/:$PATH"

WORKDIR /app
ADD pyproject.toml /app
ADD uv.lock /app
ADD .python-version /app
RUN CMAKE_ARGS="-DGGML_CUDA=on  -DLLAVA_BUILD=off" uv sync --locked


ADD ./service /app/service
COPY --from=frontend /service/static /app/service/static

# Sync the project into a new environment, asserting the lockfile is up to date
ENV PATH="/app/.venv/bin:$PATH"

WORKDIR /app

CMD [ "python", "-m", "uvicorn", "service.main:app", "--host", "0.0.0.0", "--port", "8000" ]