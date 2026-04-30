# agent/agent.py

import os
import json
from dotenv import load_dotenv
from openai import AzureOpenAI
from tool_client import call_tool


load_dotenv()

endpoint = os.getenv("ENDPOINT")
model_name = os.getenv("MODEL_NAME")
deployment = os.getenv("DEPLOYMENT_NAME")
 
subscription_key = os.getenv("API_KEY")
api_version = os.getenv("API_VERSION")
 
client = AzureOpenAI(
    api_version=api_version,
    azure_endpoint=endpoint,
    api_key=subscription_key,
)


MODEL = os.getenv("MODEL", "gpt-4o")


# Schedule‑specific tools (match your MCP server)
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "book_meeting",
            "description": "Book a meeting with title, ISO start time, duration, participants, and description.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "start_time": {"type": "string"},
                    "duration_minutes": {"type": "integer"},
                    "participants": {"type": "array", "items": {"type": "string"}},
                    "description": {"type": "string"},
                },
                "required": ["title", "start_time", "duration_minutes"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_meetings",
            "description": "List all upcoming meetings.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_meeting_details",
            "description": "Get details of a specific meeting by ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "meeting_id": {"type": "string"}}
                },
                "required": ["meeting_id"],
            },
        },
    {
        "type": "function",
        "function": {
            "name": "update_meeting",
            "description": "Update meeting title, time, or duration.",
            "parameters": {
                "type": "object",
                "properties": {
                    "meeting_id": {"type": "string"},
                    "title": {"type": "string"},
                    "start_time": {"type": "string"},
                    "duration_minutes": {"type": "integer"},
                },
                "required": ["meeting_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_meeting",
            "description": "Delete/cancel a meeting by ID.",
            "parameters": {
                "type": "object",
                "properties": {"meeting_id": {"type": "string"}},
                "required": ["meeting_id"],
            },
        },
    },
]


def run_agent(user_input: str) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a meeting scheduler assistant. Use the tools to book, list, update, or cancel meetings. "
                "Always ask for confirmation before deleting or changing anything."
            ),
        },
        {"role": "user", "content": user_input},
    ]

    while True:
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = resp.choices[0].message
        print("DEBUG - Agent response:", resp)
        if msg.tool_calls:
            for tool_call in msg.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)

                tool_result = call_tool(name, args)

                messages.append(msg)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(tool_result),
                    }
                )
        else:
            return msg.content