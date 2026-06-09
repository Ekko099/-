FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

ENV PORT=7860
EXPOSE 7860

CMD ["python", "lead_platform_app_v3.py", "--prod", "--host", "0.0.0.0", "--port", "7860"]
