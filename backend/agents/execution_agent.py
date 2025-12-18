import asyncio
import time
import requests
from playwright.sync_api import sync_playwright

UI_BASE_URL = "http://127.0.0.1:5000"
API_BASE_URL = "http://127.0.0.1:8001"


def _try_selectors(page, selectors_str, action_fn, timeout):
    """Try multiple CSS selectors (comma-separated) until one works."""
    selectors = [s.strip() for s in selectors_str.split(',')]
    last_error = None

    for selector in selectors:
        try:
            action_fn(selector, timeout)
            return selector  # Return the working selector
        except Exception as e:
            last_error = e
            continue

    # If none worked, raise the last error
    if last_error:
        raise last_error
    raise Exception(f"No valid selector found in: {selectors_str}")


def _run_playwright_sync(state):
    """Run Playwright UI tests in sync mode - executed in a thread pool."""
    executed_steps = []
    DEFAULT_TIMEOUT = 15000  # 15 seconds default

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            # Set default timeout for all operations
            page.set_default_timeout(DEFAULT_TIMEOUT)

            for step in state["test_plan"]:
                action = step.get("action", "")
                target = step.get("target", "")
                data = step.get("data", "")
                timeout = step.get("timeout", DEFAULT_TIMEOUT)

                step_info = {"action": action, "target": target, "status": "executed"}

                if action == "navigate":
                    # Handle both full URLs and paths
                    url = target if target.startswith("http") else UI_BASE_URL + target
                    page.goto(url, timeout=timeout, wait_until="domcontentloaded")
                    # Auto-wait after navigation
                    page.wait_for_load_state("networkidle", timeout=timeout)

                elif action == "type":
                    # Wait for element to be visible first
                    page.wait_for_selector(target, state="visible", timeout=timeout)
                    page.fill(target, data, timeout=timeout)

                elif action == "click":
                    # Wait for element to be visible and clickable
                    page.wait_for_selector(target, state="visible", timeout=timeout)
                    page.click(target, timeout=timeout)

                elif action == "assert_text_contains":
                    time.sleep(0.5)  # Small wait for content to render
                    page.wait_for_selector(target, timeout=timeout)
                    content = page.inner_text(target, timeout=timeout)
                    if data.lower() not in content.lower():
                        raise AssertionError(f"Expected '{data}' not found in element '{target}'. Actual content: {content[:200]}")

                elif action == "assert_page_contains_text":
                    # Flexible text assertion - searches entire page for text
                    time.sleep(1)  # Wait for any dynamic content to render
                    # Try multiple strategies to find the text
                    text_to_find = data.lower()
                    found = False

                    # Strategy 1: Check full page content
                    page_content = page.content().lower()
                    if text_to_find in page_content:
                        found = True

                    # Strategy 2: Try to find by text locator
                    if not found:
                        try:
                            text_locator = page.get_by_text(data, exact=False)
                            if text_locator.count() > 0:
                                found = True
                        except:
                            pass

                    # Strategy 3: Check body inner text
                    if not found:
                        body_text = page.inner_text("body").lower()
                        if text_to_find in body_text:
                            found = True

                    if not found:
                        # Take screenshot for debugging
                        page.screenshot(path=f"debug_{state.get('test_id', 'unknown')}.png")
                        visible_text = page.inner_text("body")[:500]
                        raise AssertionError(f"Expected text '{data}' not found on page. Visible text: {visible_text}")

                    step_info["found_text"] = data

                elif action == "assert_visible":
                    # Try multiple selector strategies
                    time.sleep(0.5)
                    found = False
                    selectors_to_try = [target]

                    # If target looks like a class or id, also try common variations
                    if target.startswith(".") or target.startswith("#"):
                        base_name = target[1:]
                        selectors_to_try.extend([
                            f"#{base_name}",
                            f".{base_name}",
                            f"[class*='{base_name}']",
                            f"[id*='{base_name}']"
                        ])

                    for selector in selectors_to_try:
                        try:
                            page.wait_for_selector(selector, state="visible", timeout=3000)
                            found = True
                            step_info["used_selector"] = selector
                            break
                        except:
                            continue

                    if not found:
                        page.wait_for_selector(target, state="visible", timeout=timeout)

                elif action == "wait":
                    wait_time = int(data) if data else 1000
                    time.sleep(wait_time / 1000)

                elif action == "select":
                    page.wait_for_selector(target, state="visible", timeout=timeout)
                    page.select_option(target, data, timeout=timeout)

                elif action == "hover":
                    page.wait_for_selector(target, state="visible", timeout=timeout)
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
            "steps": executed_steps,
            "failed_at_step": len(executed_steps) + 1
        }
    return state


# Store auth token for reuse across tests in the same session
_auth_token_cache = {}


def _get_auth_token(base_url: str) -> str:
    """Get authentication token by logging in. Cache it for reuse."""
    global _auth_token_cache

    if base_url in _auth_token_cache:
        return _auth_token_cache[base_url]

    # Try to login with test credentials
    login_endpoints = ["/login"]
    test_credentials = [
        
        {"username": "admin", "password": "admin123"},
        
    ]

    for login_endpoint in login_endpoints:
        for creds in test_credentials:
            try:
                url = base_url + login_endpoint
                response = requests.post(url, json=creds, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    # Try common token field names
                    token = data.get("access_token") or data.get("token") or data.get("auth_token") or data.get("jwt")
                    if token:
                        _auth_token_cache[base_url] = token
                        return token
            except:
                continue

    return None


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
                requires_auth = step.get("requires_auth", "no").lower() == "yes"
                expected_status = step.get("expected_status", 200)
                expected_response = step.get("expected_response", "")

                # Handle case where endpoint already contains full URL
                if endpoint.startswith("http://") or endpoint.startswith("https://"):
                    url = endpoint
                    base_url = "/".join(endpoint.split("/")[:3])  # Extract base URL
                else:
                    # Ensure endpoint starts with /
                    if endpoint and not endpoint.startswith("/"):
                        endpoint = "/" + endpoint
                    url = API_BASE_URL + endpoint
                    base_url = API_BASE_URL

                # Add authentication header if required
                if requires_auth and "Authorization" not in headers:
                    # First, check if user provided a token in Excel
                    user_token = state.get("auth_token", "")
                    if user_token:
                        headers["Authorization"] = f"Bearer {user_token}"
                    else:
                        # Try to get token by logging in
                        token = _get_auth_token(base_url)
                        if token:
                            headers["Authorization"] = f"Bearer {token}"

                step_info = {
                    "action": action,
                    "method": method,
                    "endpoint": endpoint,
                    "requires_auth": requires_auth,
                    "auth_added": requires_auth and "Authorization" in headers,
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
