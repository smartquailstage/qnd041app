FROM mirror.gcr.io/library/python:3.12-slim
LABEL maintainer="support@smartquail.io"

# -----------------------------
# Variables de entorno
# -----------------------------
ENV PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    NODE_VERSION=qnd041app \
    NODE_APP_NAME=qnd041app \
    USER=qnd111 \
    VERSION=111

#ENV HF_HOME="/${NODE_VERSION}/${NODE_APP_NAME}/models/hf_cache"
#ENV TORCH_HOME="/${NODE_VERSION}/${NODE_APP_NAME}/models/torch_cache"

# -----------------------------
# Dependencias del sistema
# (uWSGI + WeasyPrint + Pillow)
# -----------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    libc6-dev \
    python3-dev \
    libpcre2-dev \
    libssl-dev \
    libjpeg-dev \
    zlib1g-dev \
    libffi-dev \
    gettext \
    curl \
    git \
    ca-certificates \
    fonts-dejavu-core \
    fonts-liberation \
    fonts-noto \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

# Instalar uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# -----------------------------
# Clonar el proyecto
# -----------------------------
RUN git clone https://github.com/smartquailstage/${NODE_VERSION}.git

# -----------------------------
# Archivos del proyecto
# -----------------------------
COPY ./${VERSION}.txt /${VERSION}.txt
COPY ./scripts /scripts
COPY ./uwsgi_pro.ini /${NODE_VERSION}/${NODE_APP_NAME}/uwsgi_pro.ini
#COPY ./migrates/entrada.csv /${NODE_VERSION}/${NODE_APP_NAME}/entrada.csv

# -----------------------------
# Directorio de trabajo
# -----------------------------
WORKDIR /${NODE_VERSION}/${NODE_APP_NAME}

# -----------------------------
# Virtualenv + dependencias Python con uv
# -----------------------------
RUN uv venv /py --seed && \
    uv pip install --no-cache-dir --python /py/bin/python -r /${VERSION}.txt 

# -----------------------------
# Crear usuario no-root
# -----------------------------
RUN useradd --no-create-home --shell /usr/sbin/nologin ${USER}

# -----------------------------
# Carpetas necesarias
# -----------------------------
RUN mkdir -p \
        static \
        media \
        /var/log/uwsgi \
    && chown -R ${USER}:${USER} \
        static \
        media \
        /var/log/uwsgi \
        /${NODE_VERSION}

# -----------------------------
# Descarga de Pesos IA (TimesFM)
# -----------------------------
#RUN uv pip install --python /py/bin/python huggingface_hub && \
#    /py/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='google/timesfm-3.0-pytorch', local_dir='models/timesfm/checkpoints')"

# -----------------------------
# PATH
# -----------------------------
ENV PATH="/py/bin:/scripts:$PATH"

# -----------------------------
# Permisos scripts
# -----------------------------
RUN chmod +x /scripts/uwsgi.sh

# -----------------------------
# Usuario final
# -----------------------------
USER ${USER}

# -----------------------------
# Puerto
# -----------------------------
EXPOSE 9000

# -----------------------------
# Comando de inicio
# -----------------------------
CMD ["uwsgi.sh"]