FROM python:3.12-slim
LABEL org.opencontainers.image.source="https://github.com/YauhenBichel/localpix" \
      org.opencontainers.image.description="Read, check and cover private values in pictures and PDFs, on your own machine" \
      org.opencontainers.image.licenses="MIT"
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr poppler-utils \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY . .
RUN pip install --no-cache-dir ".[pdf]"
WORKDIR /work
# Mount the folder with your files at /work. Run with --network none.
ENTRYPOINT ["localpix"]
