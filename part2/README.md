# Lab Queue

Cloud Computing Course - Fall 1405

**Student:** Amirmohammad Khaleghi  
**Student ID:** 40231014

## Description

A simple FIFO laboratory queue implemented using the Python
standard library. Each name is stored as one line in a text file.

## API

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | /health | Check service health |
| POST | /join | Add a person to the queue |
| POST | /next | Remove the first person |

The join endpoint accepts a JSON body such as:

```json
{"name": "Ali"}
```

All responses use plain text.

## Run tests

From the repository root:

```bash
cd part2
python -m pip install -r requirements-dev.txt
pytest
```

Use Python 3.12 in a virtual environment for local development.

## Build and run with Docker

From the part2 directory:

```bash
docker build -t lab-queue:local .
docker run --rm -p 127.0.0.1:8000:8000 lab-queue:local
```

## Configuration

- PORT: HTTP server port (default: 8000)
- DATA_DIR: Queue storage directory (default: /data)

## Run with Docker Compose

Copy the example environment file:

```bash
cp .env.example .env
```

Build and start the application:

```bash
docker compose up -d --build
```

Check the service:

```bash
docker compose ps
curl http://localhost:8000/health
```

## Postman

Import the collection located at:

`postman/lab-queue.postman_collection.json`

The default base URL is:

`http://localhost:8000`

For remote development, use SSH local port forwarding.

## Data persistence

Queue entries are stored in `/data/queue.txt`.

The `queue-data` named Docker volume preserves queue data
when the application container is removed and recreated.

To recreate the application without deleting its data:

```bash
docker compose stop app
docker compose rm -f app
docker compose up -d app
```

Do not remove the named volume unless you intend to delete
the stored queue data.

## Current limitations

The initial file-based queue is not safe for concurrent
access by multiple application replicas. This issue will
be addressed using file locking and atomic file replacement.
