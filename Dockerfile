FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_APP=app
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY run.py ./run.py
RUN mkdir -p /app/instance && chown -R 10001:10001 /app
USER 10001:10001
EXPOSE 5000
CMD ["sh", "-c", "flask --app app init-db && python run.py"]
