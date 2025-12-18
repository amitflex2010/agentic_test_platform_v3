from fastapi import FastAPI, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import json
from graph.test_graph import build_graph

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
graph = build_graph()

RUNS = []


def parse_request_body(body_str):
    """Parse API request body from string to dict."""
    if pd.isna(body_str) or body_str == "":
        return None
    try:
        return json.loads(str(body_str))
    except json.JSONDecodeError:
        return None


def safe_int(value, default=200):
    """Safely convert value to int."""
    if pd.isna(value):
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def safe_str(value, default=""):
    """Safely convert value to string."""
    if pd.isna(value):
        return default
    return str(value)


def detect_test_type(df):
    """Detect if the Excel file contains UI or API tests based on columns."""
    columns = [col.lower() for col in df.columns]
    # API test files have these columns
    if "endpoint" in columns and "method" in columns:
        return "API"
    return "UI"


@app.post("/run")
async def run_tests(file: UploadFile, test_type: str = Query(default=None)):
    df = pd.read_excel(file.file)
    results = []

    # Auto-detect test type if not provided
    detected_type = test_type or detect_test_type(df)

    if detected_type == "API":
        # Process API Tests
        # Expected columns: Test_ID, Test_Title, Precondition, Method, Endpoint, Request_Body, Expected_Status, Expected_Response
        # Optional columns: Requires_Auth (Yes/No), Auth_Token, Headers
        for _, row in df.iterrows():
            # Parse headers if provided
            headers_str = safe_str(row.get("Headers", ""))
            headers = None
            if headers_str:
                try:
                    headers = json.loads(headers_str)
                except json.JSONDecodeError:
                    headers = None

            # Check requires_auth column
            requires_auth = safe_str(row.get("Requires_Auth", "")).lower()
            if requires_auth not in ["yes", "no"]:
                requires_auth = "no"

            # Get auth token if provided
            auth_token = safe_str(row.get("Auth_Token", ""))

            state = {
                "test_id": safe_str(row.get("Test_ID", "")),
                "test_type": "API",
                "test_title": safe_str(row.get("Test_Title", "")),
                "precondition": safe_str(row.get("Precondition", "")),
                "raw_steps": [],
                "expected_result": safe_str(row.get("Expected_Response", "")),
                "api_endpoint": safe_str(row.get("Endpoint", "")),
                "api_method": safe_str(row.get("Method", "GET")),
                "api_request_body": parse_request_body(row.get("Request_Body", "")),
                "api_expected_status": safe_int(row.get("Expected_Status", 200)),
                "api_expected_response": safe_str(row.get("Expected_Response", "")),
                "headers": headers,
                "requires_auth": requires_auth,
                "auth_token": auth_token,
                "intent": None,
                "test_plan": None,
                "execution_result": None,
                "agent_trace": [],
                "report": None,
                "report_data": None
            }
            final = await graph.ainvoke(state)
            RUNS.append(final)
            results.append(final)
    else:
        # Process UI Tests
        # Expected columns: Test_ID, Test_Title, Expected_Result
        # Optional columns: Test_Steps (JSON array of steps), Precondition, URL
        for _, row in df.iterrows():
            # Parse test steps if provided in Excel
            raw_steps_str = safe_str(row.get("Test_Steps", ""))
            raw_steps = []
            if raw_steps_str:
                try:
                    raw_steps = json.loads(raw_steps_str)
                except json.JSONDecodeError:
                    # If not JSON, treat as newline-separated steps
                    raw_steps = [s.strip() for s in raw_steps_str.split('\n') if s.strip()]

            state = {
                "test_id": safe_str(row.get("Test_ID", "")),
                "test_type": "UI",
                "test_title": safe_str(row.get("Test_Title", "")),
                "precondition": safe_str(row.get("Precondition", "")),
                "raw_steps": raw_steps,
                "expected_result": safe_str(row.get("Expected_Result", "")),
                "ui_url": safe_str(row.get("URL", "")),  # Optional custom URL
                "api_endpoint": None,
                "api_method": None,
                "api_request_body": None,
                "api_expected_status": None,
                "api_expected_response": None,
                "intent": None,
                "test_plan": None,
                "execution_result": None,
                "agent_trace": [],
                "report": None,
                "report_data": None
            }
            final = await graph.ainvoke(state)
            RUNS.append(final)
            results.append(final)

    return results


@app.get("/runs")
def runs():
    return RUNS
