import json
from services.llm_service import call_llm, parse_json_response


UI_BASE_URL = "http://127.0.0.1:5000"
API_BASE_URL = "http://127.0.0.1:8001"


def planning_agent(state):
    test_type = state.get("test_type", "UI")
    intent = state.get("intent", {})

    if test_type == "API":
        # Use LLM to generate API test plan
        system_prompt = """You are a test automation expert. Generate a detailed API test execution plan.
Return a JSON object with the following structure:
{
    "test_plan": [
        {
            "action": "api_request",
            "step_description": "Description of what this step does",
            "method": "HTTP method (GET, POST, PUT, DELETE, etc.)",
            "endpoint": "The API endpoint path only (e.g., '/users', '/login') - DO NOT include the base URL",
            "headers": {"header_name": "header_value"} or null,
            "request_body": {} or null,
            "expected_status": 200,
            "expected_response": "Expected content in response",
            "assertions": ["List of assertions to verify"]
        }
    ]
}
IMPORTANT: The "endpoint" field must contain ONLY the path (like "/users" or "/api/health"), NOT the full URL. The base URL will be added automatically.
Generate a comprehensive test plan based on the test intent."""

        user_prompt = f"""Generate an API test plan for:
- Test ID: {state.get("test_id", "")}
- Test Title: {state.get("test_title", "")}
- Intent: {json.dumps(intent)}
- API Base URL: {API_BASE_URL}
- Method: {state.get("api_method", "GET")}
- Endpoint: {state.get("api_endpoint", "")}
- Request Body: {state.get("api_request_body", "")}
- Expected Status: {state.get("api_expected_status", 200)}
- Expected Response: {state.get("api_expected_response", "")}"""

        response = call_llm(system_prompt, user_prompt, json_response=True)
        plan_data = parse_json_response(response)
        state["test_plan"] = plan_data.get("test_plan", [])

    else:
        # Use LLM to generate UI test plan with Playwright actions
        system_prompt = """You are a UI test automation expert using Playwright. Generate a detailed UI test execution plan.
Return a JSON object with the following structure:
{
    "test_plan": [
        {
            "action": "navigate|type|click|assert_text_contains|assert_visible|wait|select|hover",
            "step_description": "Description of what this step does",
            "target": "CSS selector or URL path for navigate",
            "data": "Data to type or text to assert (if applicable)",
            "timeout": 5000
        }
    ]
}

Available actions:
- navigate: Go to a URL path (target = URL path like "/login")
- type: Type text into an input field (target = CSS selector, data = text to type)
- click: Click an element (target = CSS selector)
- assert_text_contains: Check if element contains text (target = CSS selector, data = expected text)
- assert_visible: Check if element is visible (target = CSS selector)
- wait: Wait for a duration (data = milliseconds as string)
- select: Select dropdown option (target = CSS selector, data = option value)
- hover: Hover over element (target = CSS selector)

Use common CSS selectors like:
- input[name='username'], input[type='email'], input[id='password']
- button[type='submit'], button.login-btn, a.nav-link
- #element-id, .class-name, [data-testid='value']

Generate a realistic test plan that a QA engineer would create."""

        user_prompt = f"""Generate a UI test plan for:
- Test ID: {state.get("test_id", "")}
- Test Title: {state.get("test_title", "")}
- Precondition: {state.get("precondition", "")}
- Expected Result: {state.get("expected_result", "")}
- Intent: {json.dumps(intent)}
- UI Base URL: {UI_BASE_URL}

Create step-by-step Playwright actions to execute this test."""

        response = call_llm(system_prompt, user_prompt, json_response=True)
        plan_data = parse_json_response(response)
        state["test_plan"] = plan_data.get("test_plan", [])

    state["agent_trace"].append("Plan")
    return state
