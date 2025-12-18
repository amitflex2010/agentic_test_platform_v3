from services.llm_service import call_llm, parse_json_response


def understanding_agent(state):
    test_type = state.get("test_type", "UI")

    if test_type == "API":
        # Use LLM to understand API test intent
        system_prompt = """You are a test analysis expert. Analyze the given API test case and extract the intent.
Return a JSON object with the following structure:
{
    "type": "API_TEST",
    "description": "Brief description of what this test is checking",
    "method": "HTTP method (GET, POST, PUT, DELETE, etc.)",
    "endpoint": "The API endpoint being tested",
    precondition: "Precondition for the test",
    "headers": null or the headers object,
    requires_auth: "Does this endpoint require authentication? (yes or no)",
    "request_body": null or the request body object,
    "expected_status": HTTP status code expected (integer),
    "expected_response": "Expected response content or pattern",
    "test_purpose": "The main purpose/goal of this test"
}"""

        user_prompt = f"""Analyze this API test case:
- Test ID: {state.get("test_id", "")}
- Test Title: {state.get("test_title", "")}
- Precondition: {state.get("precondition", "")}
- Method: {state.get("api_method", "GET")}
- Headers: {state.get("headers", "")}
- Endpoint: {state.get("api_endpoint", "")}
- requires_auth: {state.get("requires_auth", "no")}
- Request Body: {state.get("api_request_body", "")}
- Expected Status: {state.get("api_expected_status", 200)}
- Expected Response: {state.get("api_expected_response", "")}"""

        response = call_llm(system_prompt, user_prompt, json_response=True)
        state["intent"] = parse_json_response(response)

    else:
        # Use LLM to understand UI test intent
        system_prompt = """You are a test analysis expert. Analyze the given UI test case and extract the intent.
Return a JSON object with the following structure:
{
    "type": "The type of UI test (e.g., UI_LOGIN, UI_REGISTER, UI_NAVIGATION, UI_FORM_SUBMIT, UI_SEARCH, UI_CRUD, etc.)",
    "description": "Brief description of what this test is checking",
    "user_actions": ["List of user actions that need to be performed"],
    "target_page": "The page or section being tested",
    "expected_outcome": "What should happen if the test passes",
    "test_purpose": "The main purpose/goal of this test"
}"""

        user_prompt = f"""Analyze this UI test case:
- Test ID: {state.get("test_id", "")}
- Test Title: {state.get("test_title", "")}
- Precondition: {state.get("precondition", "")}
- Expected Result: {state.get("expected_result", "")}"""

        response = call_llm(system_prompt, user_prompt, json_response=True)
        state["intent"] = parse_json_response(response)

    state["agent_trace"].append("Understand")
    return state
