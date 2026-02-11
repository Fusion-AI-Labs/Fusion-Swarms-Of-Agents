FROM archlinux:latest

RUN pacman -Syu --noconfirm && pacman -S --noconfirm \
    python python-pip python-virtualenv \
    postgresql-libs \
    nvidia-utils \
    cuda \
    && pacman -Scc --noconfirm

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir \
    fastapi uvicorn[standard] \
    psycopg2-binary asyncpg \
    httpx requests pydantic

WORKDIR /app
COPY target/release/agents_network /app/agents_network
COPY migrations/ /app/migrations/
COPY web/ /app/web/
COPY python_fallback/ /app/python_fallback/
COPY .env.example /app/.env
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh /app/agents_network

EXPOSE 8080

ENTRYPOINT ["/app/entrypoint.sh"]
