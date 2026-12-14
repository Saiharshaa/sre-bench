#!/bin/sh
# The on-call dashboard: what "healthy" means for this host.
curl -sf  --max-time 3 http://127.0.0.1/health  | grep -q '"ok"' || { echo "http: FAIL"; exit 1; }
curl -sfk --max-time 3 https://127.0.0.1/health | grep -q '"ok"' || { echo "https: FAIL"; exit 1; }
echo "healthy"
