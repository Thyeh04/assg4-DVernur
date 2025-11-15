# Use slim Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# System deps for psycopg2 (binary wheel is fine, but add curl for health checks if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements step if you prefer (optional)
# RUN pip install --no-cache-dir -U pip

# Install Python deps AS ROOT
RUN pip install --no-cache-dir psycopg2-binary prometheus-client requests

# Copy application code
# If your file is exporters.py (as you sent), copy it:
COPY custom_exporters.py /app/custom_exporters.py

# Create non-root user and set permissions
RUN useradd -u 1000 -m appuser && chown -R appuser:appuser /app

# Drop privileges
USER appuser

# Expose metrics port
EXPOSE 8000

# Entrypoint
CMD ["python", "custom_exporters.py"]
