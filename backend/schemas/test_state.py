from typing import TypedDict, List, Dict, Any, Optional, Literal

class TestState(TypedDict):
    test_id: str
    test_type: Literal["UI", "API"]  # UI or API test
    test_title: Optional[str]
    precondition: Optional[str]
    raw_steps: List[str]
    expected_result: str
    # API-specific fields
    api_endpoint: Optional[str]
    api_method: Optional[str]
    api_request_body: Optional[Dict[str, Any]]
    api_expected_status: Optional[int]
    api_expected_response: Optional[str]
    # Common fields
    intent: Optional[Dict[str, Any]]
    test_plan: Optional[List[Dict[str, Any]]]
    execution_result: Optional[Dict[str, Any]]
    agent_trace: List[str]
    report: Optional[str]
    report_data: Optional[Dict[str, Any]]  # Structured report data from LLM
