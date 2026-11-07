FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx supervisor build-essential default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

RUN mkdir -p logs \
    && cp deploy/supervisor.conf /etc/supervisor/conf.d/greenhouse.conf \
    && cp deploy/nginx.conf /etc/nginx/sites-available/greenhouse \
    && ln -s /etc/nginx/sites-available/greenhouse /etc/nginx/sites-enabled/greenhouse \
    && rm /etc/nginx/sites-enabled/default

CMD ["sh", "-c", "python manage.py migrate --noinput && supervisord -n -c /etc/supervisor/supervisord.conf"]
