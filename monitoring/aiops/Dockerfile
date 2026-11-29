FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir requests
COPY detector.py .
CMD ["python", "-u", "detector.py"]