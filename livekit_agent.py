import time
import asyncio
import os
import requests
from livekit import agents
from livekit.agents import (
    AgentSession,
    Agent,
    RoomInputOptions,
    RunContext,
    function_tool,
)
from livekit.plugins import openai
from dotenv import load_dotenv

load_dotenv()


# Tool to create a query
@function_tool
async def create_query(context: RunContext, query: str, caller_id: str = "default"):
    """
    Create a query for the local business and return the query ID.
    """

    # TODO: source host and port from env
    url = "http://localhost:8000/create_query"
    payload = {"caller_id": caller_id, "question": query}
    headers = {"Content-Type": "application/json"}
    response = requests.post(url, json=payload, headers=headers)

    if response.status_code == 200:
        data = response.json()
        query_id = data.get("request_id")
        pending = data.get("pending")
        if not pending:
            # Resolved immediately
            resolution = data.get("response")
            return {"resolution": resolution}

        return {"query_id": query_id}
    else:
        return {"error": "Failed to create query"}


# Tool to check the resolution of a query
@function_tool
async def check_query_resolution(
    context: RunContext, query_id: str, original_query: str
):
    """
    Periodically check the resolution of a query and update the knowledge base.
    """
    url = f"http://localhost:8000/check_query/{query_id}"
    headers = {"Content-Type": "application/json"}

    while True:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            status = data.get("status")

            if status == "RESOLVED":
                resolution = data.get("response")
                return {"resolution": resolution}
            else:
                await asyncio.sleep(5)
        elif response.status_code == 404:
            return {"error": "Query ID not found"}
        else:
            return {"error": "Failed to retrieve query resolution"}


# Define the agent
async def entrypoint(ctx: agents.JobContext):
    await ctx.connect()

    agent = Agent(
        instructions=(
            "You are a friendly assistant for a local salon. Answer questions accurately if you know the answer. "
            "For unknown queries, use the available tools to create and resolve queries. Update your knowledge "
            "base when new resolutions are provided."
        ),
        tools=[create_query, check_query_resolution],
    )

    session = AgentSession(llm=openai.realtime.RealtimeModel(voice="coral"))

    await session.start(
        room=ctx.room,
        agent=agent,
        room_input_options=RoomInputOptions(),
    )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
