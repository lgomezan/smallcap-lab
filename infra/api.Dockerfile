# The API and its backtests, for a hosting service. Built from the root of the repository.
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1
WORKDIR /srv/services/api
COPY services/api/requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt
COPY services/api/alembic.ini .
COPY services/api/alembic alembic
COPY services/api/app app
COPY fixtures/academy /srv/fixtures/academy
RUN SCL_DATABASE_URL=postgresql://build python -m app.hosted --bake \
  && python -m compileall -q app alembic \
  && useradd --system scl && chown -R scl /srv/data
USER scl
CMD ["python", "-m", "app.hosted"]
