#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1

if [ -f .venv/bin/activate ]; then
  source .venv/bin/activate
fi

names=(mcp physical cloud power resource l1 l2)
ports=(8080 8111 8112 8113 8114 8101 8102)
cmds=(
  "python mcp_server/server.py"
  "uvicorn root_agent.l1_manager.physical_agent.agent:a2a_app --port 8111"
  "uvicorn root_agent.l1_manager.cloud_agent.agent:a2a_app --port 8112"
  "uvicorn root_agent.l2_manager.power_agent.agent:a2a_app --port 8113"
  "uvicorn root_agent.l2_manager.resource_agent.agent:a2a_app --port 8114"
  "uvicorn root_agent.l1_manager.agent:a2a_app --port 8101"
  "uvicorn root_agent.l2_manager.agent:a2a_app --port 8102"
)

mkdir -p logs

busy=""
for p in "${ports[@]}"; do
  if nc -z localhost "$p" 2>/dev/null; then busy="$busy $p"; fi
done
if [ -n "$busy" ]; then
  echo "Ports already in use:$busy. Run ./stop_all.sh first."
  exit 1
fi

export PYTHONWARNINGS=ignore

for i in "${!names[@]}"; do
  nohup ${cmds[$i]} >> "logs/${names[$i]}.log" 2>&1 &
  up=0
  for t in $(seq 1 30); do
    sleep 2
    if nc -z localhost "${ports[$i]}" 2>/dev/null; then up=1; break; fi
  done
  if [ "$up" -eq 1 ]; then
    echo "${ports[$i]} UP"
  else
    echo "${ports[$i]} FAILED to start (see logs/${names[$i]}.log)"
  fi
done

echo "Now run: adk run root_agent"
