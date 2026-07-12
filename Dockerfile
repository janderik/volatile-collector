FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y procps net-tools && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/evidence

ENTRYPOINT ["python", "src/cli.py"]
CMD ["collect", "--all", "--output", "/app/evidence"]
