# Literature Review Streamlit UI image.
# Build from the repository root:
#   docker build -f streamlit_ui/Dockerfile -t tiferet-lit-review-streamlit-ui .

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501

WORKDIR /src

# System deps for building scientific wheels pulled by tiferet-h5 / tables.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libhdf5-dev git \
    && rm -rf /var/lib/apt/lists/*

COPY . /src

# Install the lit-review app first (pins tiferet to 2.0.x), then Streamlit
# stack without letting tiferet-streamlit / tiferet-elements upgrade tiferet
# past that pin. Relax the streamlit declared floor, then install this surface.
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . \
    && pip install --no-cache-dir \
        'tiferet-monday @ git+https://github.com/greatstrength/tiferet-monday.git@v1.x-proto' \
    && pip install --no-cache-dir 'streamlit>=1.36.0' 'toml>=0.10' 'packaging>=23' \
    && pip install --no-cache-dir --no-deps 'tiferet-streamlit==1.0.1' \
    && PYTHONPATH=/src python -m streamlit_ui.compat \
    && pip install --no-cache-dir --no-deps 'tiferet-elements==1.0.0' \
    && pip install --no-cache-dir --no-deps ./streamlit_ui

EXPOSE 8501

CMD ["streamlit", "run", "streamlit_ui/lit_review_streamlit_ui.py", \
     "--server.address=0.0.0.0", "--server.port=8501"]
