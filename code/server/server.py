from typing import List, Dict, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, Depends, HTTPException, status, Request
from pydantic import BaseModel
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import create_agent
from langchain_core.messages import SystemMessage
import os
import requests
from dotenv import load_dotenv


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
def api_book_meeting(req: BookMeetingRequest, request: Request):
    try:
        # Extract JWT from incoming request headers
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        print("jwt_token in api_book_meeting:", jwt_token)  # Debug print to check JWT token value
        print("Booking meeting with details:", req.dict())
        headers = {"Authorization": f"Bearer {jwt_token}"}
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
def api_list_meetings(request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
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
def api_get_meeting_details(req: GetMeetingDetailsRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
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


# Check availability / Find free slots
class CheckAvailabilityRequest(BaseModel):
    date: str  # ISO date string (YYYY-MM-DD)
    duration_minutes: int = 60

@app.post("/tools/check_availability")
def api_check_availability(req: CheckAvailabilityRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        # Get start and end of the day
        date_obj = datetime.fromisoformat(req.date)
        start_of_day = date_obj.replace(hour=9, minute=0, second=0, microsecond=0)  # 9 AM
        end_of_day = date_obj.replace(hour=17, minute=0, second=0, microsecond=0)   # 5 PM
        
        # Get meetings for the day
        params = {
            'start_date': start_of_day.isoformat(),
            'end_date': end_of_day.isoformat()
        }
        
        response = requests.get(
            "http://localhost:5000/api/meetings/range",
            headers=headers,
            params=params,
            timeout=10,
        )
        response.raise_for_status()
        meetings = response.json().get("meetings", [])
        
        # Find free slots (simplified - 9 AM to 5 PM, 1-hour slots)
        free_slots = []
        current_time = start_of_day
        
        while current_time + timedelta(minutes=req.duration_minutes) <= end_of_day:
            slot_end = current_time + timedelta(minutes=req.duration_minutes)
            
            # Check if this slot conflicts with any meeting
            conflict = False
            for meeting in meetings:
                meeting_start = datetime.fromisoformat(meeting['start'])
                meeting_end = datetime.fromisoformat(meeting['end'])
                
                if (current_time < meeting_end and slot_end > meeting_start):
                    conflict = True
                    break
            
            if not conflict:
                free_slots.append({
                    'start': current_time.isoformat(),
                    'end': slot_end.isoformat()
                })
            
            current_time += timedelta(minutes=30)  # 30-minute increments
        
        return {
            "tool": "check_availability",
            "result": {
                "date": req.date,
                "free_slots": free_slots,
                "total_free_slots": len(free_slots)
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check availability: {str(e)}"
        )


# Get upcoming meetings
class GetUpcomingMeetingsRequest(BaseModel):
    limit: int = 5

@app.post("/tools/get_upcoming_meetings")
def api_get_upcoming_meetings(req: GetUpcomingMeetingsRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        params = {'limit': req.limit}
        response = requests.get(
            "http://localhost:5000/api/meetings/upcoming",
            headers=headers,
            params=params,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return {
            "tool": "get_upcoming_meetings",
            "result": data,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get upcoming meetings: {str(e)}"
        )


# Check meeting conflicts
class CheckConflictsRequest(BaseModel):
    start_time: str
    duration_minutes: int

@app.post("/tools/check_conflicts")
def api_check_conflicts(req: CheckConflictsRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        payload = {
            "start_time": req.start_time,
            "duration": req.duration_minutes
        }
        
        response = requests.post(
            "http://localhost:5000/api/meetings/conflicts",
            headers=headers,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return {
            "tool": "check_conflicts",
            "result": data,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check conflicts: {str(e)}"
        )


# Update meeting participants
class UpdateParticipantsRequest(BaseModel):
    meeting_id: str
    participants: List[str]

@app.post("/tools/update_participants")
def api_update_participants(req: UpdateParticipantsRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        payload = {"participants": req.participants}
        
        response = requests.put(
            f"http://localhost:5000/api/meetings/{req.meeting_id}/participants",
            headers=headers,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        return {
            "tool": "update_participants",
            "result": {"message": "Participants updated successfully"},
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update participants: {str(e)}"
        )


# Add meeting notes
class AddNotesRequest(BaseModel):
    meeting_id: str
    notes: str

@app.post("/tools/add_notes")
def api_add_notes(req: AddNotesRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        payload = {"notes": req.notes}
        
        response = requests.post(
            f"http://localhost:5000/api/meetings/{req.meeting_id}/notes",
            headers=headers,
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        return {
            "tool": "add_notes",
            "result": {"message": "Notes added successfully"},
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add notes: {str(e)}"
        )


# Get user profile
@app.post("/tools/get_user_profile")
def api_get_user_profile(request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        response = requests.get(
            "http://localhost:5000/api/user/profile",
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return {
            "tool": "get_user_profile",
            "result": data,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get user profile: {str(e)}"
        )


# Update user preferences
class UpdatePreferencesRequest(BaseModel):
    preferences: Dict[str, str]  # Flexible preferences object

@app.post("/tools/update_preferences")
def api_update_preferences(req: UpdatePreferencesRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        response = requests.put(
            "http://localhost:5000/api/user/preferences",
            headers=headers,
            json=req.preferences,
            timeout=10,
        )
        response.raise_for_status()
        return {
            "tool": "update_preferences",
            "result": {"message": "Preferences updated successfully"},
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update preferences: {str(e)}"
        )


# Suggest meeting times (smart scheduling)
class SuggestMeetingTimesRequest(BaseModel):
    duration_minutes: int = 60
    preferred_days: Optional[List[str]] = None  # ["monday", "tuesday", etc.]
    days_ahead: int = 7

@app.post("/tools/suggest_meeting_times")
def api_suggest_meeting_times(req: SuggestMeetingTimesRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
        
        suggestions = []
        current_date = datetime.now()
        
        for day_offset in range(req.days_ahead):
            check_date = current_date + timedelta(days=day_offset)
            
            # Skip weekends unless specified
            if req.preferred_days:
                day_name = check_date.strftime("%A").lower()
                if day_name not in [d.lower() for d in req.preferred_days]:
                    continue
            
            if check_date.weekday() >= 5:  # Saturday = 5, Sunday = 6
                continue
                
            # Check availability for this day
            date_str = check_date.date().isoformat()
            avail_req = CheckAvailabilityRequest(date=date_str, duration_minutes=req.duration_minutes)
            avail_result = api_check_availability(avail_req, request)
            
            # Take top 3 slots for this day
            free_slots = avail_result["result"]["free_slots"][:3]
            for slot in free_slots:
                suggestions.append({
                    "date": date_str,
                    "start_time": slot["start"],
                    "end_time": slot["end"],
                    "day_of_week": check_date.strftime("%A")
                })
        
        return {
            "tool": "suggest_meeting_times",
            "result": {
                "suggestions": suggestions[:10],  # Top 10 suggestions
                "total_suggestions": len(suggestions)
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to suggest meeting times: {str(e)}"
        )


# Update meeting
class UpdateMeetingRequest(BaseModel):
    meeting_id: str
    title: Optional[str] = None
    start_time: Optional[str] = None
    duration_minutes: Optional[int] = None

@app.post("/tools/update_meeting")
def api_update_meeting(req: UpdateMeetingRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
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
def api_delete_meeting(req: DeleteMeetingRequest, request: Request):
    try:
        auth_header = request.headers.get("Authorization", "")
        jwt_token = auth_header.replace("Bearer ", "") if auth_header else ""
        headers = {"Authorization": f"Bearer {jwt_token}"}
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
            "check_availability",
            "get_upcoming_meetings",
            "check_conflicts",
            "update_participants",
            "add_notes",
            "get_user_profile",
            "update_preferences",
            "suggest_meeting_times",
            "chat_scheduleai",
        ]
    }


# Application startup: set an example or real JWT token
@app.on_event("startup")
async def startup_event():
    # In practice, this should come from env or auth
    app.state.jwt_token = "Bearer your-fake-jwt-token-for-demo"  # or from env