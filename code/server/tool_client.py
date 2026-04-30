import os
import requests
from dotenv import load_dotenv

load_dotenv()

MCP_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000")

from main import CURRENT_JWT_TOKEN  # or same shared module

def call_tool(tool_name: str, arguments: dict) -> dict:
    # Read the shared JWT
    if not CURRENT_JWT_TOKEN or not CURRENT_JWT_TOKEN[0]:
        return {"error": "JWT token not set"}

    headers = {
        "Authorization": f"Bearer {CURRENT_JWT_TOKEN[0]}",
        "Content-Type": "application/json",
    }
    url = f"{MCP_URL}/tools/{tool_name}"
    response = requests.post(url, json=arguments, headers=headers)

    if response.status_code != 200:
        return {"error": f"Tool call failed: HTTP {response.status_code}\n{response.text}"}

    return response.json()