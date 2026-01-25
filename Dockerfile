# Use Python 3.12 slim image (Debian-based) to match your venv version
FROM python:3.12-slim

# Environment Variables to keep things clean and non-interactive
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive \
    PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true \
    PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium

# 1. Install System Dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    imagemagick \
    pandoc \
    texlive-latex-base \
    texlive-fonts-recommended \
    texlive-extra-utils \
    texlive-latex-extra \
    poppler-utils \
    chromium \
    chromium-driver \
    nodejs \
    npm \
    git \
    && rm -rf /var/lib/apt/lists/*

# 2. Configure ImageMagick Policy (Critical for PDF ops)
RUN sed -i 's/rights="none" pattern="PDF"/rights="read|write" pattern="PDF"/' /etc/ImageMagick-6/policy.xml || true

# 3. Install Mermaid Filter (via NPM) for Markdown diagrams
RUN npm install -g mermaid-filter

# 4. Set Working Directory
WORKDIR /app

# 5. Install Python Dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copy Application Code
COPY . .

# 7. Create necessary directories
RUN mkdir -p files/imported files/staging files/output logs temp static/img

# 8. Expose the port
EXPOSE 5000

# 9. Start the application
CMD ["python", "app.py"]
