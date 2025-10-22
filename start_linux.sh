#!/usr/bin/env bash
set -xe

source venv/bin/activate

uvicorn kb_main:app --reload &
KNOWLEDGE_BASE_API_SERVER_PID=$!

python livekit_agent.py dev &
LIVEKIT_AGENT_PID=$!

function cleanup() {
    echo "Cleaning up..."
    kill -TERM $KNOWLEDGE_BASE_API_SERVER_PID 2>/dev/null || true
    kill -TERM $LIVEKIT_AGENT_PID 2>/dev/null || true
    wait $KNOWLEDGE_BASE_API_SERVER_PID $LIVEKIT_AGENT_PID 2>/dev/null || true
}

trap cleanup EXIT

wait $KNOWLEDGE_BASE_API_SERVER_PID
wait $LIVEKIT_AGENT_PID
