#!/usr/bin/env bash
# Frees host ports used by this stack, stops any existing compose project, then runs docker compose up.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Host ports published in docker-compose.yml
PORTS=(5433 8000 5173)

free_port() {
  local port=$1
  local pids

  pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
  if [[ -z "$pids" ]]; then
    return 0
  fi

  echo "Port $port in use (PID: $(echo "$pids" | tr '\n' ' ' | sed 's/ $//')) — stopping…"
  # shellcheck disable=SC2086
  kill $pids 2>/dev/null || true
  sleep 1

  pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
  if [[ -n "$pids" ]]; then
    # shellcheck disable=SC2086
    kill -9 $pids 2>/dev/null || true
  fi
}

echo "Stopping existing compose stack (if any)…"
docker compose down --remove-orphans 2>/dev/null || true

for port in "${PORTS[@]}"; do
  free_port "$port"
done

echo "Starting stack…"
exec docker compose up "$@"
