#!/usr/bin/env bash
for p in 8080 8101 8102 8111 8112 8113 8114; do
  pids=$(lsof -ti tcp:"$p" -sTCP:LISTEN 2>/dev/null)

  if [ -n "$pids" ]; then
    kill $pids 2>/dev/null
    echo "$p stopped"
  else
    echo "$p not running"
  fi
done
