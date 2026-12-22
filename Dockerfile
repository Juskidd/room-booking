FROM python:3.12.10-slim AS build
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir --prefix=/install -r /tmp/requirements.txt

FROM python:3.12.10-slim
COPY --from=build /install /usr/local
WORKDIR /srv
RUN useradd --create-home booking
COPY app app
COPY migrations migrations
COPY alembic.ini openapi.yaml ./
COPY stub_calendar stub_calendar
USER booking
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

