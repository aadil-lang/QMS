FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install dependencies first — separate layer so Docker cache is reused
# when only source code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

EXPOSE 8000

# --reload is for development; swap to --workers 2 for production
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
