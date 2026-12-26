#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

wait_for_log_event() {
  local event="$1"
  local timeout_seconds="$2"
  local baseline_lines="$3"
  local service="${4:-}"
  for _ in $(seq 1 "$timeout_seconds"); do
    logs=$(docker compose logs --no-color monitor 2>/dev/null |
      tail -n +"$((baseline_lines + 1))")
    matches=$(printf '%s\n' "$logs" | grep "\"event\": \"${event}\"" |
      { if [ -n "$service" ]; then grep "\"service\": \"${service}\""; else cat; fi; } || true)
    if [ -n "$matches" ]; then
      echo "observed event=${event} service=${service:-any} timestamp=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
      printf '%s\n' "$matches" | tail -1
      return 0
    fi
    sleep 1
  done
  echo "::error::timed out waiting for event='${event}' service='${service:-any}' after ${timeout_seconds}s" >&2
  docker compose ps >&2 || true
  docker compose logs --no-color monitor 2>&1 | tail -n 40 >&2 || true
  return 1
}

restore_normal() {
  unset SLOWWEB_NEVER_READY SLOWWEB_STARTUP_DELAY_SECONDS TEST_CONTROL_ENABLED
  docker compose up -d --force-recreate slowweb monitor >/dev/null 2>&1 || true
}
trap 'restore_normal; docker compose down -v --remove-orphans >/dev/null 2>&1 || true' EXIT

SLOWWEB_NEVER_READY=false SLOWWEB_STARTUP_DELAY_SECONDS=15 TEST_CONTROL_ENABLED=true \
  docker compose up -d --force-recreate slowweb monitor
wait_for_log_event ready 30 0 slowweb

SLOWWEB_NEVER_READY=true SLOWWEB_STARTUP_DELAY_SECONDS=0 TEST_CONTROL_ENABLED=true \
  docker compose up -d --force-recreate slowweb monitor
baseline=$(docker compose logs --no-color monitor 2>/dev/null | wc -l | tr -d ' ')
wait_for_log_event unhealthy 45 "$baseline" slowweb

docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":true}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'
baseline=$(docker compose logs --no-color monitor 2>/dev/null | wc -l | tr -d ' ')
wait_for_log_event recovered 30 "$baseline" slowweb

docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":false}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'
baseline=$(docker compose logs --no-color monitor 2>/dev/null | wc -l | tr -d ' ')
wait_for_log_event unhealthy 45 "$baseline" slowweb
