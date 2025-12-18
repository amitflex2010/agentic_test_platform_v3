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
            "requires_auth": "yes or no",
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
- Headers: {state.get("headers", "")}
- requires_auth: {state.get("requires_auth", "no")}
- Auth Token: {state.get("auth_token", "")}
- Endpoint: {state.get("api_endpoint", "")}
- Request Body: {state.get("api_request_body", "")}
- Expected Status: {state.get("api_expected_status", 200)}
- Expected Response: {state.get("api_expected_response", "")}"""

        response = call_llm(system_prompt, user_prompt, json_response=True)
        plan_data = parse_json_response(response)
        state["test_plan"] = plan_data.get("test_plan", [])

    else:
        # Check if user provided raw steps in Excel
        raw_steps = state.get("raw_steps", [])
        custom_url = state.get("ui_url", "")
        url_info = custom_url if custom_url else UI_BASE_URL

        # Use LLM to generate UI test plan with Playwright actions
        # The LLM will use user-provided steps as a foundation and enhance them
        system_prompt = """You are a UI test automation expert using Playwright. Your task is to convert test steps into executable Playwright actions.

CRITICAL: If user-provided test steps are given, you MUST:
1. Follow the exact sequence and intent of those steps
2. Convert each user step into one or more Playwright actions
3. Use any CSS selectors, element IDs, or field names mentioned in the user steps (e.g., "dom id is username" means use "#username")
4. Add appropriate wait steps between actions for stability
5. Do NOT skip or ignore any user-provided steps

Return a JSON object with the following structure:
{
    "test_plan": [
        {
            "action": "navigate|type|click|assert_text_contains|assert_page_contains_text|assert_visible|wait|select|hover",
            "step_description": "Description of what this step does",
            "target": "CSS selector or URL path for navigate (not needed for assert_page_contains_text)",
            "data": "Data to type or text to assert (if applicable)",
            "timeout": 10000
        }
    ]
}

Available actions:
- navigate: Go to a URL (target = full URL or path like "/login")
- type: Type text into an input field (target = CSS selector, data = text to type)
- click: Click an element (target = CSS selector)
- assert_text_contains: Check if SPECIFIC element contains text (target = CSS selector, data = expected text)
- assert_page_contains_text: Check if text exists ANYWHERE on page (data = text to find, target = not needed)
- assert_visible: Check if element is visible (target = CSS selector)
- wait: Wait for a duration (data = milliseconds as string)
- select: Select dropdown option (target = CSS selector, data = option value)
- hover: Hover over element (target = CSS selector)

IMPORTANT - CHOOSING THE RIGHT ASSERTION:
- Use "assert_page_contains_text" when checking for error messages, success messages, or any text where you don't know the exact CSS selector
- Use "assert_text_contains" only when you know the exact CSS selector of the element
- For error/success messages after form submission, ALWAYS use "assert_page_contains_text"

SELECTOR RULES:
1. If user says "dom id is X" or "id is X", use "#X" as the selector
2. If user provides a selector (like #username, .login-btn), USE IT EXACTLY
3. If user mentions "username field", derive: #username
4. If user says "click Login button", try: button:has-text('Login')
5. Always add wait step (1000-2000ms) after clicking submit/login buttons
6. Use timeout of 10000ms for all actions"""

        # Build detailed user prompt based on whether steps are provided
        if raw_steps:
            steps_formatted = "\n".join([f"  {i+1}. {step}" for i, step in enumerate(raw_steps)])
            user_prompt = f"""Convert these user-provided test steps into Playwright actions:

USER TEST STEPS (MUST FOLLOW THESE):
{steps_formatted}

CONTEXT:
- Test ID: {state.get("test_id", "")}
- Test Title: {state.get("test_title", "")}
- Precondition: {state.get("precondition", "")}
- Expected Result: {state.get("expected_result", "")}
- Intent Analysis: {json.dumps(intent)}
- UI Base URL: {url_info}

Convert EACH user step into appropriate Playwright actions. Extract any selectors, field names, or element references from the user steps. Add wait steps for stability."""
        else:
            user_prompt = f"""Generate a UI test plan for:
- Test ID: {state.get("test_id", "")}
- Test Title: {state.get("test_title", "")}
- Precondition: {state.get("precondition", "")}
- Expected Result: {state.get("expected_result", "")}
- Intent: {json.dumps(intent)}
- UI Base URL: {url_info}

Create step-by-step Playwright actions to execute this test. Add wait steps after navigation."""

        response = call_llm(system_prompt, user_prompt, json_response=True)
        plan_data = parse_json_response(response)
        state["test_plan"] = plan_data.get("test_plan", [])

    state["agent_trace"].append("Plan")
    return state
