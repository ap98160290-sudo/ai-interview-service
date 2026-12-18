# AI Interview Service

FastAPI service for scheduling AI-led interviews, generating interview questions,
processing candidate audio and CVs, and sending interview feedback.

## Requirements

- Python 3.10 or newer
- PostgreSQL
- Groq API credentials
- Jitsi as a Service credentials and an RSA private key
- SMTP credentials for email delivery

## Local setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install application dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in the values for your environment.
   Keep `.env` and the JAAS private key out of source control. The default
   private-key example path is ignored by Git.

4. Apply database migrations:

   ```bash
   alembic upgrade head
   ```

5. Start the API from the project directory:

   ```bash
   uvicorn app.main:app --reload
   ```

The scheduling page is available at
[`http://localhost:8000/frontend_schedule.html`](http://localhost:8000/frontend_schedule.html).
The candidate page is served at
[`http://localhost:8000/frontend.html`](http://localhost:8000/frontend.html).
The API documentation is available at
[`http://localhost:8000/docs`](http://localhost:8000/docs).

Set `FRONTEND_URL` to the full public candidate page URL. CORS is restricted to
that URL's origin.

## Docker

Build the image from the project directory:

```bash
docker build -t ai-interview-service .
```

Provide environment variables and the JAAS private key through your deployment
platform's secret manager. Do not copy `.env`, private keys, uploaded files, or
database files into the image.

## Tests

Install development dependencies and run the test suite:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Database migrations

```bash
alembic revision --autogenerate -m "describe the schema change"
alembic upgrade head
alembic current
alembic history
alembic downgrade -1
```
