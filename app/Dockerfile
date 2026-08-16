FROM python:3.10-slim

WORKDIR /app

RUN pip install --no-cache-dir flask requests prometheus_client

# Copy everything in ./app (including app.py and templates/)
COPY . .

EXPOSE 5000

CMD ["python", "app.py"]
