# Base images are pinned by digest (multi-platform indexes: linux/amd64 and linux/arm64).
# Update tag and digest together; see doc/operations.md.
FROM ghcr.io/astral-sh/uv:0.13.17@sha256:8378047194bd6f361220fb1a9af9cebb3f348ae967f2c7d5997d47fc3dd64fe9 AS uv

FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS patched-base
# Debian security updates released after this upstream image was published.
# Keep exact package versions; fail the build if the required fixes are unavailable.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        libc6=2.41-12+deb13u6 libc-bin=2.41-12+deb13u6 \
        libssl3t64=3.5.10-1~deb13u1 openssl=3.5.10-1~deb13u1 \
        libzstd1=1.5.7+dfsg-1+deb13u1 passwd=1:4.17.5-0+deb13u1 \
    && dpkg-query -W libc6 libc-bin libssl3t64 openssl libzstd1 passwd \
    && test "$(dpkg-query -W -f='${Version}' libc6)" = '2.41-12+deb13u6' \
    && test "$(dpkg-query -W -f='${Version}' libssl3t64)" = '3.5.10-1~deb13u1' \
    && test "$(dpkg-query -W -f='${Version}' openssl)" = '3.5.10-1~deb13u1' \
    && test "$(dpkg-query -W -f='${Version}' libzstd1)" = '1.5.7+dfsg-1+deb13u1' \
    && test "$(dpkg-query -W -f='${Version}' passwd)" = '1:4.17.5-0+deb13u1' \
    && rm -rf /var/lib/apt/lists/*

FROM patched-base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1 \
    UV_PYTHON=/usr/local/bin/python \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev --no-editable

FROM patched-base
RUN groupadd --gid 10001 noroshi \
    && useradd --uid 10001 --gid 10001 --no-create-home --home-dir /nonexistent \
        --shell /usr/sbin/nologin noroshi \
    && install --directory --owner=10001 --group=10001 --mode=0700 /data /backups
COPY --from=build /app /app
ENV PATH=/app/bin:/usr/local/bin:/usr/bin:/bin \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NOROSHI_DB_PATH=/data/noroshi.sqlite3 \
    NOROSHI_BACKUP_DIR=/backups \
    NOROSHI_HEALTH_PATH=/tmp/health.json \
    NOROSHI_TOKEN_FILE=/run/secrets/noroshi_token
USER 10001:10001
WORKDIR /data
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ["python", "-m", "noroshi", "healthcheck"]
ENTRYPOINT ["python", "-m", "noroshi"]
CMD ["run"]
