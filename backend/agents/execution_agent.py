import asyncio
import time
import requests
from playwright.sync_api import sync_playwright

UI_BASE_URL = "http://127.0.0.1:5000"
API_BASE_URL = "http://127.0.0.1:8001"


def _run_playwright_sync(state):
    """Run Playwright UI tests in sync mode - executed in a thread pool."""
    executed_steps = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            for step in state["test_plan"]:
                action = step.get("action", "")
                target = step.get("target", "")
                data = step.get("data", "")
                timeout = step.get("timeout", 5000)

                step_info = {"action": action, "target": target, "status": "executed"}

                if action == "navigate":
                    # Handle both full URLs and paths
                    url = target if target.startswith("http") else UI_BASE_URL + target
                    page.goto(url, timeout=timeout)

                elif action == "type":
                    page.fill(target, data, timeout=timeout)

                elif action == "click":
                    page.click(target, timeout=timeout)

                elif action == "assert_text_contains":
                    time.sleep(0.5)  # Small wait for content to load
                    content = page.inner_text(target, timeout=timeout)
                    if data not in content:
                        raise AssertionError(f"Expected '{data}' not found in '{target}'")

                elif action == "assert_visible":
                    page.wait_for_selector(target, state="visible", timeout=timeout)

                elif action == "wait":
                    wait_time = int(data) if data else 1000
                    time.sleep(wait_time / 1000)

                elif action == "select":
                    page.select_option(target, data, timeout=timeout)

                elif action == "hover":
                    page.hover(target, timeout=timeout)

                elif action == "screenshot":
                    page.screenshot(path=f"screenshot_{state.get('test_id', 'unknown')}.png")

                executed_steps.append(step_info)

            browser.close()

        state["execution_result"] = {
            "status": "PASS",
            "steps_executed": len(executed_steps),
            "steps": executed_steps
        }
    except Exception as e:
        state["execution_result"] = {
            "status": "FAIL",
            "error": str(e),
            "steps_executed": len(executed_steps),
            "steps": executed_steps
        }
    return state


def _run_api_test_sync(state):
    """Run API tests using requests library - executed in a thread pool."""
    executed_steps = []
    try:
        for step in state["test_plan"]:
            action = step.get("action", "")

            if action == "api_request":
                method = step.get("method", "GET").upper()
                endpoint = step.get("endpoint", "")
                request_body = step.get("request_body")
                headers = step.get("headers") or {}
                expected_status = step.get("expected_status", 200)
                expected_response = step.get("expected_response", "")

                # Handle case where endpoint already contains full URL
                if endpoint.startswith("http://") or endpoint.startswith("https://"):
                    url = endpoint
                else:
                    # Ensure endpoint starts with /
                    if endpoint and not endpoint.startswith("/"):
                        endpoint = "/" + endpoint
                    url = API_BASE_URL + endpoint

                step_info = {
                    "action": action,
                    "method": method,
                    "endpoint": endpoint,
                    "status": "executed"
                }

                # Make the API request based on method
                if method == "GET":
                    response = requests.get(url, headers=headers, timeout=30)
                elif method == "POST":
                    response = requests.post(url, json=request_body, headers=headers, timeout=30)
                elif method == "PUT":
                    response = requests.put(url, json=request_body, headers=headers, timeout=30)
                elif method == "PATCH":
                    response = requests.patch(url, json=request_body, headers=headers, timeout=30)
                elif method == "DELETE":
                    response = requests.delete(url, headers=headers, timeout=30)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

                step_info["response_status"] = response.status_code
                executed_steps.append(step_info)

                # Check status code
                if response.status_code != expected_status:
                    raise AssertionError(
                        f"Expected status {expected_status}, got {response.status_code}"
                    )

                # Check expected response in response body if provided
                if expected_response:
                    response_text = response.text
                    if expected_response not in response_text:
                        raise AssertionError(
                            f"Expected '{expected_response}' not found in response: {response_text[:200]}"
                        )

                state["execution_result"] = {
                    "status": "PASS",
                    "response_status": response.status_code,
                    "response_body": response.text[:500],
                    "steps_executed": len(executed_steps),
                    "steps": executed_steps
                }
    except Exception as e:
        state["execution_result"] = {
            "status": "FAIL",
            "error": str(e),
            "steps_executed": len(executed_steps),
            "steps": executed_steps
        }
    return state


async def execution_agent(state):
    state["agent_trace"].append("Execute")
    test_type = state.get("test_type", "UI")

    if test_type == "API":
        # Run API tests in a thread pool
        result = await asyncio.to_thread(_run_api_test_sync, state)
    else:
        # Run UI tests with Playwright in a thread pool
        result = await asyncio.to_thread(_run_playwright_sync, state)

    return result
