# Public deployment image (Linux x86_64 or aarch64). See DEPLOYMENT.md.
# Local Windows use is unchanged and does not need this file.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.29 /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    ISLAMAI_HOME=/data \
    ISLAMAI_PUBLIC=1

WORKDIR /app

# Dependencies first, so code edits do not reinstall PyTorch.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --python /usr/local/bin/python3.12

COPY . .

RUN useradd --create-home --uid 10001 islamai \
    && mkdir -p /data && chown -R islamai:islamai /data /app
USER islamai

VOLUME ["/data"]
EXPOSE 8000

# Bind to all interfaces inside the container only; docker-compose keeps the
# port off the public internet and Cloudflare Tunnel is the sole way in.
CMD ["uv", "run", "--no-sync", "chainlit", "run", "src/app.py", "--headless", "--host", "0.0.0.0", "--port", "8000"]
