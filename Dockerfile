# dockerfile for django site
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=False \
    DJANGO_SUPERUSER_USERNAME=owen \
    DJANGO_SUPERUSER_EMAIL=owenschu7@gmail.com \
    DJANGO_SUPERUSER_PASSWORD=bruhbruh

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --noinput

EXPOSE 8080

CMD python manage.py migrate --noinput && \
    (python manage.py createsuperuser --noinput || true) && \
    gunicorn pokertrainer.wsgi:application --bind 0.0.0.0:${PORT:-8080} --workers 1 --threads 8 --timeout 0
