from typing import List, Dict, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import create_agent
from langchain_core.messages import SystemMessage
import os
import requests
from dotenv import load_dotenv

# Global JWT token for API calls
CURRENT_JWT_TOKEN = [""] #


load_dotenv()

# ========== MCP‑STYLE FASTAPI SERVER ==========

app = FastAPI(title="ScheduleAI MCP‑style HTTP Server")


# -------- Tools as HTTP endpoints --------

# Book meeting
class BookMeetingRequest(BaseModel):
    title: str
    start_time: str
    duration_minutes: int
    participants: Optional[List[str]] = None
    description: Optional[str] = ""

@app.post("/tools/book_meeting")
def api_book_meeting(req: BookMeetingRequest):
    try:
        print("jwt_token in api_book_meeting:", CURRENT_JWT_TOKEN[0])  # Debug print to check JWT token value
        print("Booking meeting with details:", req.dict())
        headers = {"Authorization": f"Bearer { CURRENT_JWT_TOKEN[0]}"}
        payload = {
            "title": req.title,
            "start_time": req.start_time,
            "duration": req.duration_minutes,
            "participants": req.participants or [],
            "description": req.description or "",
        }
        response = requests.post(
            "http://localhost:5000/api/meetings",
            headers=headers,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
        meeting_id = result.get("meeting_id", "created")

        return {
            "tool": "book_meeting",
            "result": {
                "success": True,
                "meeting_id": meeting_id,
                "details": f"{req.title} at {req.start_time} for {req.duration_minutes} minutes"
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to book meeting: {str(e)}"
        )


# List meetings
@app.post("/tools/list_meetings")
def api_list_meetings():
    try:
        headers = {"Authorization": f"Bearer { CURRENT_JWT_TOKEN[0]}"}
        response = requests.get(
            "http://localhost:5000/api/meetings",
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json().get("meetings", [])
        return {
            "tool": "list_meetings",
            "result": data,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to list meetings: {str(e)}"
        )


# Get meeting details
class GetMeetingDetailsRequest(BaseModel):
    meeting_id: str

@app.post("/tools/get_meeting_details")
def api_get_meeting_details(req: GetMeetingDetailsRequest):
    try:
        headers = {"Authorization": f"Bearer { CURRENT_JWT_TOKEN[0]}"}
        response = requests.get(
            f"http://localhost:5000/api/meetings/{req.meeting_id}",
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        return {
            "tool": "get_meeting_details",
            "result": response.json(),
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get meeting details: {str(e)}"
        )


# Update meeting
class UpdateMeetingRequest(BaseModel):
    meeting_id: str
    title: Optional[str] = None
    start_time: Optional[str] = None
    duration_minutes: Optional[int] = None

@app.post("/tools/update_meeting")
def api_update_meeting(req: UpdateMeetingRequest):
    try:
        headers = {"Authorization": f"Bearer { CURRENT_JWT_TOKEN[0]}"}
        payload = {}
        if req.title: payload["title"] = req.title
        if req.start_time: payload["start_time"] = req.start_time
        if req.duration_minutes: payload["duration"] = req.duration_minutes

        response = requests.put(
            f"http://localhost:5000/api/meetings/{req.meeting_id}",
            headers=headers,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        return {
            "tool": "update_meeting",
            "result": {"message": "Meeting updated successfully!"},
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update meeting: {str(e)}"
        )


# Delete meeting
class DeleteMeetingRequest(BaseModel):
    meeting_id: str

@app.post("/tools/delete_meeting")
def api_delete_meeting(req: DeleteMeetingRequest):
    try:
        headers = {"Authorization": f"Bearer { CURRENT_JWT_TOKEN[0]}"}
        response = requests.delete(
            f"http://localhost:5000/api/meetings/{req.meeting_id}",
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        return {
            "tool": "delete_meeting",
            "result": {"message": "Meeting deleted successfully!"},
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete meeting: {str(e)}"
        )


# Optional: expose the agent itself as a “chat” tool
class ChatRequest(BaseModel):
    message: str

@app.post("/tools/chat_scheduleai")
def api_chat_scheduleai(req: ChatRequest):
    try:
        # Pass JWT to tools via global (or you can pass contexts differently)
        app.state.jwt_token = f"Bearer {app.state.jwt_token.split('Bearer ')[-1]}"

        messages = [{"role": "user", "content": req.message}]
        result = base_agent.invoke({"messages": messages})
        content = result.get("output", str(result))

        return {
            "tool": "chat_scheduleai",
            "result": {"response": content}
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(e)}"
        )


# Health/status endpoint
@app.get("/")
def health():
    return {
        "status": "ScheduleAI MCP‑style HTTP server running",
        "tools": [
            "book_meeting",
            "list_meetings",
            "get_meeting_details",
            "update_meeting",
            "delete_meeting",
            "chat_scheduleai",
        ]
    }


# Application startup: set an example or real JWT token
@app.on_event("startup")
async def startup_event():
    # In practice, this should come from env or auth
    app.state.jwt_token = "Bearer your-fake-jwt-token-for-demo"  # or from env