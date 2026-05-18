FROM python:3.11-slim
WORKDIR /app
RUN pip install flask psycopg2-binary
COPY app.py .
COPY templates/ templates/
COPY static/ static/
CMD ["python", "app.py"]
