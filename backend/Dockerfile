FROM python:3.12-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app/backend
RUN apt-get update && apt-get install -y --no-install-recommends build-essential default-libmysqlclient-dev pkg-config && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home rankpath
COPY backend/ .
COPY database/ /app/database/
RUN mkdir -p staticfiles && chown rankpath staticfiles
USER rankpath
EXPOSE 8000
CMD ["sh","-c","python manage.py collectstatic --noinput && exec waitress-serve --listen=0.0.0.0:8000 config.wsgi:application"]
