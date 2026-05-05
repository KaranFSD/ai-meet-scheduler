# agent/agent.py

import os
import json
from datetime import datetime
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
                    "meeting_id": {"type": "string"}
                },
                "required": ["meeting_id"],
            },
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
    {
        "type": "function",
        "function": {
            "name": "check_availability",
            "description": "Check available time slots for a specific date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                    "duration_minutes": {"type": "integer", "default": 60}
                },
                "required": ["date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_upcoming_meetings",
            "description": "Get upcoming meetings within a specified limit.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "default": 5}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_conflicts",
            "description": "Check if a proposed meeting time conflicts with existing meetings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_time": {"type": "string", "description": "ISO format datetime"},
                    "duration_minutes": {"type": "integer"}
                },
                "required": ["start_time", "duration_minutes"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_participants",
            "description": "Update the participants list for a meeting.",
            "parameters": {
                "type": "object",
                "properties": {
                    "meeting_id": {"type": "string"},
                    "participants": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["meeting_id", "participants"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_notes",
            "description": "Add notes to a meeting.",
            "parameters": {
                "type": "object",
                "properties": {
                    "meeting_id": {"type": "string"},
                    "notes": {"type": "string"}
                },
                "required": ["meeting_id", "notes"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_user_profile",
            "description": "Get the current user's profile information.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_preferences",
            "description": "Update user preferences and settings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "preferences": {"type": "object", "description": "Key-value pairs of preferences"}
                },
                "required": ["preferences"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "suggest_meeting_times",
            "description": "Suggest optimal meeting times based on availability and preferences.",
            "parameters": {
                "type": "object",
                "properties": {
                    "duration_minutes": {"type": "integer", "default": 60},
                    "preferred_days": {"type": "array", "items": {"type": "string"}},
                    "days_ahead": {"type": "integer", "default": 7}
                },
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
    current_date = datetime.now().strftime("%Y-%m-%d")
    current_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    messages = [
        {
            "role": "system",
            "content": (
                f"You are an intelligent meeting scheduling assistant. Today is {current_date} (current time: {current_datetime}). "
                "You can help users book, manage, and organize their meetings. "
                "You have access to comprehensive scheduling tools including:\n"
                "- Booking and managing meetings\n"
                "- Checking availability and finding free time slots\n"
                "- Detecting scheduling conflicts\n"
                "- Managing meeting participants and notes\n"
                "- Getting user preferences and suggesting optimal meeting times\n"
                "- Providing detailed meeting information and upcoming schedules\n\n"
                "Always be helpful, proactive, and confirm actions before making changes. "
                "When suggesting times, consider work hours (typically 9 AM - 5 PM) and avoid weekends unless specified. "
                "Be conversational and provide context about what you're doing. "
                f"Use today's date ({current_date}) as the reference point for relative dates like 'tomorrow', 'next week', etc."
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