# Literature Review Flask API image.
# Build from the repository root:
#   docker build -f flask_api/Dockerfile -t tiferet-lit-review-flask-api .

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_HOST=0.0.0.0 \
    FLASK_PORT=8888

WORKDIR /src

# System deps for building scientific wheels pulled by tiferet-h5 / tables.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libhdf5-dev git \
    && rm -rf /var/lib/apt/lists/*

COPY . /src

# Install the lit-review app first (pins tiferet to 2.0.x), then Flask stack
# without letting tiferet-flask upgrade tiferet past that pin. Finally install
# this project's package metadata from flask_api/pyproject.toml.
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . \
    && pip install --no-cache-dir \
        'tiferet-monday @ git+https://github.com/greatstrength/tiferet-monday.git@v1.x-proto' \
    && pip install --no-cache-dir 'tiferet-openapi>=1.0.0' 'flask>=3.1.2' 'flask_cors>=6.0.1' \
    && pip install --no-cache-dir --no-deps 'tiferet-flask==1.0.0' \
    && pip install --no-cache-dir --no-deps ./flask_api

EXPOSE 8888

CMD ["python", "flask_api/lit_review_flask_api.py"]
