FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir --prefer-binary -r requirements.txt

# Copy source
COPY . .

# Create exports directory
RUN mkdir -p exports

EXPOSE 8000 8501
