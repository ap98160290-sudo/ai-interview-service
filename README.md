# AI Interview Service

FastAPI service for scheduling AI-led interviews, generating interview questions,
processing candidate audio and CVs, and sending interview feedback.

## Run from Docker Hub (no repository clone required)

The published image is `prince060100/ai-interview-service:latest`. You need
Docker, a PostgreSQL database reachable from the Docker container, Groq and JAAS
credentials, an RSA private key for JAAS, and SMTP credentials.

1. Create a folder for the runtime configuration and persistent uploads:

   ```bash
   mkdir -p ai-interview-service/secrets ai-interview-service/uploads
   cd ai-interview-service
   ```

2. Download `docker.env.example` from this repository's GitHub page, save it as
   `.env` in this folder, and replace every placeholder with your own values.
   The template contains no real credentials. Do not publish or share your
   completed `.env` file.

3. Place your JAAS private key at `secrets/jaas_private_key.pem`. Keep it
   private; it is mounted read-only into the container.

4. Pull the published image:

   ```bash
   docker pull prince060100/ai-interview-service:latest
   ```

5. Apply database migrations using the image:

   ```bash
   docker run --rm \
     --env-file .env \
     -v "$PWD/secrets/jaas_private_key.pem:/run/secrets/jaas_private_key.pem:ro" \
     -e JAAS_PRIVATE_KEY_PATH=/run/secrets/jaas_private_key.pem \
     prince060100/ai-interview-service:latest \
     alembic upgrade head
   ```

6. Start the service:

   ```bash
   docker run --rm \
     --name ai-interview-service \
     --env-file .env \
     -p 7000:8000 \
     -v "$PWD/secrets/jaas_private_key.pem:/run/secrets/jaas_private_key.pem:ro" \
     -v "$PWD/uploads:/app/uploads" \
     -e JAAS_PRIVATE_KEY_PATH=/run/secrets/jaas_private_key.pem \
     prince060100/ai-interview-service:latest
   ```

The API and scheduling page are available locally at
[`http://localhost:7000/frontend_schedule.html`](http://localhost:7000/frontend_schedule.html).
The candidate page is at
[`http://localhost:7000/frontend.html`](http://localhost:7000/frontend.html);
API requests use the same host as the page.

### Using a Cloudflare Tunnel

To let candidates reach the local service, keep the container running and start
the tunnel in another terminal:

```bash
cloudflared tunnel --url http://localhost:7000
```

Open the scheduling page using the HTTPS URL printed by `cloudflared`, followed
by `/frontend_schedule.html`. Set `FRONTEND_URL` in `.env` to the current
tunnel's candidate page URL, such as
`https://your-current-tunnel.trycloudflare.com/frontend.html`. Since a quick
tunnel URL can change, update `FRONTEND_URL` and restart the container when it
does. For a stable URL, configure a named Cloudflare Tunnel on a domain you
control.

### Configuration notes

- `DATABASE_URL` must be reachable **from inside the container**. `localhost`
  in that URL refers to the container itself. For a PostgreSQL server running
  on the same Linux host, a host-gateway address such as `172.17.0.1` may work
  if PostgreSQL is configured to accept that connection. A managed or
  container-network database should use its reachable hostname instead.
- Use the `postgresql+psycopg2://` URL scheme with this image.
- Keep values in `.env` in `KEY=value` format. Do not add quotes around values
  when using Docker's `--env-file`.
- The image does not contain your database, `.env`, or JAAS private key.
  Environment values are passed at runtime; the key is mounted from the host.
- `docker run --rm` removes the container after it stops. The uploads folder is
  persisted on the host through the bind mount.

## Build the image yourself

From a clone of this repository:

```bash
docker build -t ai-interview-service:local .
```

Supply environment configuration and mount the JAAS key as shown above when
running the image.

## Local development without Docker

Requirements: Python 3.10 or newer, PostgreSQL, Groq and JAAS credentials,
an RSA private key, and SMTP credentials.

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

2. Install application dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in values for your environment. Keep
   `.env` and the JAAS private key out of source control.

4. Apply migrations and start the API:

   ```bash
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

The local scheduling page is at
[`http://localhost:8000/frontend_schedule.html`](http://localhost:8000/frontend_schedule.html),
the candidate page is at
[`http://localhost:8000/frontend.html`](http://localhost:8000/frontend.html),
and API documentation is at
[`http://localhost:8000/docs`](http://localhost:8000/docs).

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Database migration commands

```bash
alembic revision --autogenerate -m "describe the schema change"
alembic upgrade head
alembic current
alembic history
alembic downgrade -1
```
