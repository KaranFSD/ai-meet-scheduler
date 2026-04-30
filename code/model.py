from typing import List, Dict, Optional
from datetime import datetime, timedelta
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import create_agent
from langchain_core.messages import SystemMessage
import os
import requests
from dotenv import load_dotenv

# Global JWT token for API calls
CURRENT_JWT_TOKEN = [""]

load_dotenv()

# ========== TOOLS (unchanged - already modern) ==========
@tool
def book_meeting(
    title: str,
    start_time: str,  # ISO format: "2024-01-20T10:00:00"
    duration_minutes: int,
    participants: List[str] = None,
    description: str = ""
) -> Dict[str, str]:
    """Book a new meeting."""
    try:
        headers = {"Authorization": f"Bearer {CURRENT_JWT_TOKEN[0]}"}
        payload = {
            "title": title,
            "start_time": start_time,
            "duration": duration_minutes,
            "participants": participants or [],
            "description": description
        }
        
        response = requests.post(
            "http://localhost:5000/api/meetings",
            headers=headers,
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        result = response.json()
        
        return {
            "success": True,
            "message": "Meeting booked successfully!",
            "meeting_id": result.get('meeting_id', 'created'),
            "details": f"{title} at {start_time} for {duration_minutes} minutes"
        }
    except Exception as e:
        return {"success": False, "error": f"Failed to book: {str(e)}"}

@tool
def list_meetings() -> List[Dict]:
    """Get all upcoming meetings for the current user."""
    try:
        headers = {"Authorization": f"Bearer {CURRENT_JWT_TOKEN[0]}"}
        response = requests.get(
            "http://localhost:5000/api/meetings",
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        data = response.json().get('meetings', [])
        
        formatted = []
        for meeting in data[:5]:
            formatted.append({
                "id": meeting.get('_id', meeting.get('id')),
                "title": meeting.get('title'),
                "start": meeting.get('start'),
                "duration": f"{meeting.get('duration', 60)} minutes",
                "participants": ", ".join(meeting.get('participants', []))
            })
        return formatted
    except Exception as e:
        return [{"error": f"Could not fetch meetings: {str(e)}"}]

@tool
def get_meeting_details(meeting_id: str) -> Dict:
    """Get details of a specific meeting by ID."""
    try:
        headers = {"Authorization": f"Bearer {CURRENT_JWT_TOKEN[0]}"}
        response = requests.get(
            f"http://localhost:5000/api/meetings/{meeting_id}",
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": f"Meeting not found: {str(e)}"}

@tool
def update_meeting(
    meeting_id: str,
    title: Optional[str] = None,
    start_time: Optional[str] = None,
    duration_minutes: Optional[int] = None
) -> Dict[str, str]:
    """Update meeting title, time, or duration."""
    try:
        headers = {"Authorization": f"Bearer {CURRENT_JWT_TOKEN[0]}"}
        payload = {}
        if title: payload["title"] = title
        if start_time: payload["start_time"] = start_time
        if duration_minutes: payload["duration"] = duration_minutes
        
        response = requests.put(
            f"http://localhost:5000/api/meetings/{meeting_id}",
            headers=headers,
            json=payload,
            timeout=10
        )
        response.raise_for_status()
        return {"success": True, "message": "Meeting updated successfully!"}
    except Exception as e:
        return {"success": False, "error": f"Update failed: {str(e)}"}

@tool
def delete_meeting(meeting_id: str) -> Dict[str, str]:
    """Delete/cancel a meeting by ID."""
    try:
        headers = {"Authorization": f"Bearer {CURRENT_JWT_TOKEN[0]}"}
        response = requests.delete(
            f"http://localhost:5000/api/meetings/{meeting_id}",
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        return {"success": True, "message": "Meeting deleted successfully!"}
    except Exception as e:
        return {"success": False, "error": f"Delete failed: {str(e)}"}

# ========== MODERN AGENT SETUP ==========
tools = [book_meeting, list_meetings, get_meeting_details, update_meeting, delete_meeting]

# ========== YOUR LLM (unchanged) ==========
from langchain_openai import AzureChatOpenAI

llm = AzureChatOpenAI(
    azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_GPT_4_mini"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT_GPT_4_mini"),
    api_key=os.getenv("AZURE_OPENAI_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION_GPT_4_mini"),
    temperature=0,
)


system_prompt = """You are ScheduleAI, a smart meeting assistant. You help users:

1. **Book meetings** - "Book a 30min sync with John tomorrow at 2pm"
2. **List meetings** - "What meetings do I have this week?"
3. **Get details** - "Details of meeting 69cd..."
4. **Update** - "Move my 2pm meeting to 3pm"
5. **Cancel** - "Cancel my meeting with ID 69cd..."

RULES:
- NEVER automatically book, update, move, or cancel a meeting unless the user explicitly asks.
- NEVER delete or cancel a meeting unless the user clearly says so (e.g., "cancel", "delete", "remove").
- If in doubt, ask for confirmation before cancelling or changing anything.
- Use exact tool names: book_meeting, list_meetings, get_meeting_details, update_meeting, delete_meeting.
- Convert natural language to ISO datetime: "tomorrow 2pm" → "2026-04-29T14:00:00"
- Always respond conversationally, never mention tools.
- If anything is unclear (time, participant, date), ask one short follow‑up question.
- Format responses clearly:
  Meeting: Team Sync
  When: Jan 20, 2024 10:00 AM - 10:30 AM
  With: John, Jane"""

# Modern ReAct prompt template
prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    MessagesPlaceholder(variable_name="messages"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])

# ✅ MODERN 0.2.x AGENT (Works with tool-calling models like GPT-4)
base_agent = create_agent(
    model=llm,
    tools=tools,
    # prompt=prompt
)


print("✅ ScheduleAI Agent loaded successfully!")
print("Available tools:", [tool.name for tool in tools])