FROM python:3.10-slim
WORKDIR /app
RUN pip install --no-cache-dir flask requests
COPY master.py .
CMD ["python", "master.py"]