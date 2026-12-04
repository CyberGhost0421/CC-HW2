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

## Multiple application replicas

The final Compose configuration runs the queue service
behind an Nginx reverse proxy.

Start three application replicas:

```bash
docker compose up -d --build --scale app=3 app
docker compose up -d --scale app=3
docker compose ps
```

Nginx distributes requests between the application replicas
using Docker's internal DNS and round-robin load balancing.

Only the proxy publishes a host port.

Restart the proxy after recreating or scaling app replicas:

```bash
docker compose restart proxy
```

## Concurrent access

All application replicas share the same queue-data volume.

The queue uses fcntl.flock with an exclusive lock on a
separate queue.lock file. The lock protects the entire
read-modify-write operation.

The take operation writes the updated queue to a unique
temporary file and atomically replaces the original file
using os.replace.

File locking requires a Linux environment. Do not delete
or replace the lock file while the service is running.

## Concurrency tests

Use an initially empty queue dedicated to testing.

Run 200 concurrent join requests and drain the queue:

```bash
python tools/concurrent_join.py --url http://localhost:8000 --drain
```

To test concurrent removal, start with an empty queue,
populate it without draining, and run:

```bash
python tools/concurrent_join.py --url http://localhost:8000
python tools/concurrent_next.py --url http://localhost:8000
```

Do not automatically retry mutating requests after timeouts.

## Bonus 1: Redis backend

The original file-based queue remains available.

A separate Compose configuration provides a Redis-based
implementation with three application replicas.

Stop the file-based environment before starting Redis:

```bash
docker compose down
```

Start the Redis database and wait for it to become healthy:

```bash
docker compose -p lab-redis -f compose.redis.yaml up -d --wait db
```

Build and start three application replicas and the proxy:

```bash
docker compose -p lab-redis -f compose.redis.yaml up -d --build --scale app=3 app
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps --force-recreate proxy
```

The API remains available at http://localhost:8000.

### Redis configuration

- REDIS_HOST: Redis service name (db)
- REDIS_PORT: Internal Redis port (6379)
- REDIS_QUEUE_KEY: Queue list key (lab:queue)

Redis is not published directly to the host.

The RPUSH command atomically adds an entry and returns
the new queue length. LPOP atomically removes the first
entry. No application-level file lock is required.

### Persistence

Redis uses AOF persistence with appendfsync everysec.

The database stores its persistent data in a named Docker
volume. An unexpected crash may result in losing roughly
one second of recent changes.

### Redis tests

Run each test against an initially empty test queue:

```bash
python tools/test_redis_api.py
python tools/concurrent_join.py --url http://localhost:8000 --drain
```

To test concurrent removal, populate an empty queue and run:

```bash
python tools/concurrent_join.py --url http://localhost:8000
python tools/concurrent_next.py --url http://localhost:8000
```

### Return to the original backend

Stop the Redis environment without removing its volume:

```bash
docker compose -p lab-redis -f compose.redis.yaml down
```

Start the original file-based environment:

```bash
docker compose up -d --build --scale app=3 app
docker compose up -d --scale app=3
```

Both environments use separate persistent volumes.

## Bonus 2: Prometheus monitoring

The Redis Compose environment includes Prometheus and
Redis Exporter.

Start the database, three app replicas, proxy and monitoring:

```bash
docker compose -p lab-redis -f compose.redis.yaml up -d --wait db
docker compose -p lab-redis -f compose.redis.yaml up -d --build --scale app=3 app
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps --force-recreate proxy
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps db-exporter prometheus
```

Prometheus is available at http://localhost:9090.

For remote access, use SSH local port forwarding.

Each application replica exposes a /metrics endpoint.
Prometheus discovers all replicas using Docker DNS.

The database exporter is scraped separately on port 9121.

### Application metrics

- http_requests_total: HTTP request counter
- http_request_duration_seconds: HTTP latency histogram
- http_errors_total: HTTP error counter
- db_operation_duration_seconds: Redis operation histogram
- db_errors_total: Failed database operation counter
- queue_length: Shared queue length gauge

Scrape requests are excluded from application request metrics.

Queue length is read directly from Redis. If Redis is
unavailable, the gauge reports NaN instead of zero.

### PromQL examples

Request rate:

```promql
sum(rate(http_requests_total{job="app"}[1m]))
```

Mean HTTP latency in seconds:

```promql
sum(rate(http_request_duration_seconds_sum[1m]))
/
sum(rate(http_request_duration_seconds_count[1m]))
```

P95 HTTP latency:

```promql
histogram_quantile(0.95,
  sum by (le) (
    rate(http_request_duration_seconds_bucket[1m])
  )
)
```

HTTP error rate:

```promql
sum by (status) (rate(http_errors_total[1m]))
```

Database operation latency:

```promql
sum by (operation) (rate(db_operation_duration_seconds_sum[1m]))
/
sum by (operation) (rate(db_operation_duration_seconds_count[1m]))
```

Shared queue length:

```promql
max(queue_length)
```

Database connectivity and exporter availability:

```promql
redis_up
up{job="db"}
```

Database memory and command rate:

```promql
redis_memory_used_bytes
rate(redis_commands_processed_total[1m])
```

### Database failure experiment

Stop only the Redis container:

```bash
docker compose -p lab-redis -f compose.redis.yaml stop db
```

Queue operations should return HTTP 503 while Redis
is unavailable. The exporter should report redis_up=0.

Restart Redis:

```bash
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps --wait db
```

The application should reconnect without requiring
an application container restart.

### Monitoring storage

Prometheus stores its data in a named volume.
Time retention is 24 hours, with a size retention
threshold of 256 MB.

The original file-based implementation remains
independent of Redis and Prometheus dependencies.

## Bonus 2: Prometheus monitoring

The Redis Compose environment includes Prometheus and
Redis Exporter.

Start the database, three app replicas, proxy and monitoring:

```bash
docker compose -p lab-redis -f compose.redis.yaml up -d --wait db
docker compose -p lab-redis -f compose.redis.yaml up -d --build --scale app=3 app
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps --force-recreate proxy
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps db-exporter prometheus
```

Prometheus is available at http://localhost:9090.

For remote access, use SSH local port forwarding.

Each application replica exposes a /metrics endpoint.
Prometheus discovers all replicas using Docker DNS.

The database exporter is scraped separately on port 9121.

### Application metrics

- http_requests_total: HTTP request counter
- http_request_duration_seconds: HTTP latency histogram
- http_errors_total: HTTP error counter
- db_operation_duration_seconds: Redis operation histogram
- db_errors_total: Failed database operation counter
- queue_length: Shared queue length gauge

Scrape requests are excluded from application request metrics.

Queue length is read directly from Redis. If Redis is
unavailable, the gauge reports NaN instead of zero.

### PromQL examples

Request rate:

```promql
sum(rate(http_requests_total{job="app"}[1m]))
```

Mean HTTP latency in seconds:

```promql
sum(rate(http_request_duration_seconds_sum[1m]))
/
sum(rate(http_request_duration_seconds_count[1m]))
```

P95 HTTP latency:

```promql
histogram_quantile(0.95,
  sum by (le) (
    rate(http_request_duration_seconds_bucket[1m])
  )
)
```

HTTP error rate:

```promql
sum by (status) (rate(http_errors_total[1m]))
```

Database operation latency:

```promql
sum by (operation) (rate(db_operation_duration_seconds_sum[1m]))
/
sum by (operation) (rate(db_operation_duration_seconds_count[1m]))
```

Shared queue length:

```promql
max(queue_length)
```

Database connectivity and exporter availability:

```promql
redis_up
up{job="db"}
```

Database memory and command rate:

```promql
redis_memory_used_bytes
rate(redis_commands_processed_total[1m])
```

### Database failure experiment

Stop only the Redis container:

```bash
docker compose -p lab-redis -f compose.redis.yaml stop db
```

Queue operations should return HTTP 503 while Redis
is unavailable. The exporter should report redis_up=0.

Restart Redis:

```bash
docker compose -p lab-redis -f compose.redis.yaml up -d --no-deps --wait db
```

The application should reconnect without requiring
an application container restart.

### Monitoring storage

Prometheus stores its data in a named volume.
Time retention is 24 hours, with a size retention
threshold of 256 MB.

The original file-based implementation remains
independent of Redis and Prometheus dependencies.
