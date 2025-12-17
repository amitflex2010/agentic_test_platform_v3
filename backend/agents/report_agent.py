import json
from services.llm_service import call_llm, parse_json_response


def report_agent(state):
    test_type = state.get("test_type", "UI")
    execution_result = state.get("execution_result", {})

    system_prompt = """You are a QA reporting expert. Generate a comprehensive test execution report.
Return a JSON object with the following structure:
{
    "summary": "One-line summary of the test result",
    "status": "PASS or FAIL",
    "test_id": "The test ID",
    "test_type": "UI or API",
    "test_title": "Title of the test",
    "execution_details": {
        "steps_executed": "Number of steps executed",
        "duration_estimate": "Estimated duration",
        "assertions_passed": "Number of assertions that passed",
        "assertions_failed": "Number of assertions that failed"
    },
    "failure_analysis": "If failed, detailed analysis of what went wrong (null if passed)",
    "recommendations": "Suggestions for fixing or improving the test (null if passed)"
}"""

    user_prompt = f"""Generate a test report for:
- Test ID: {state.get("test_id", "")}
- Test Type: {test_type}
- Test Title: {state.get("test_title", "")}
- Intent: {json.dumps(state.get("intent", {}))}
- Test Plan: {json.dumps(state.get("test_plan", []))}
- Execution Result: {json.dumps(execution_result)}
- Expected Result: {state.get("expected_result", "") or state.get("api_expected_response", "")}"""

    response = call_llm(system_prompt, user_prompt, json_response=True)
    report_data = parse_json_response(response)

    # Create formatted report string
    status = execution_result.get("status", "UNKNOWN")
    summary = report_data.get("summary", f"Test {state.get('test_id', '')} completed with status: {status}")

    report_lines = [
        f"{'='*60}",
        f"TEST REPORT: {state.get('test_id', '')}",
        f"{'='*60}",
        f"Status: {status}",
        f"Type: {test_type}",
        f"Title: {state.get('test_title', 'N/A')}",
        f"Summary: {summary}",
        f"{'─'*60}",
    ]

    if status == "FAIL":
        error = execution_result.get("error", "Unknown error")
        failure_analysis = report_data.get("failure_analysis", error)
        recommendations = report_data.get("recommendations", "Review the test case and fix the issue")
        report_lines.extend([
            f"FAILURE DETAILS:",
            f"  Error: {error}",
            f"  Analysis: {failure_analysis}",
            f"  Recommendations: {recommendations}",
        ])
    elif status == "PASS" and test_type == "API":
        report_lines.extend([
            f"Response Status: {execution_result.get('response_status', 'N/A')}",
            f"Response Body: {execution_result.get('response_body', 'N/A')[:200]}...",
        ])

    report_lines.append(f"{'='*60}")

    state["report"] = "\n".join(report_lines)
    state["report_data"] = report_data  # Store structured data too
    state["agent_trace"].append("Report")
    return state
