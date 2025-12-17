import os
import json
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def call_llm(system_prompt: str, user_prompt: str, json_response: bool = False) -> str:
    """
    Call OpenAI LLM with the given prompts.
    
    Args:
        system_prompt: The system message defining the AI's role
        user_prompt: The user's input/question
        json_response: If True, request JSON formatted response
    
    Returns:
        The LLM's response as a string
    """
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    kwargs = {
        "model": "gpt-4o-mini",
        "messages": messages,
        "temperature": 0.2,
    }
    
    if json_response:
        kwargs["response_format"] = {"type": "json_object"}
    
    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content


def parse_json_response(response: str) -> dict:
    """Parse JSON response from LLM, handling potential errors."""
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        # Try to extract JSON from the response
        start = response.find('{')
        end = response.rfind('}') + 1
        if start != -1 and end > start:
            try:
                return json.loads(response[start:end])
            except json.JSONDecodeError:
                pass
        return {"error": "Failed to parse JSON", "raw": response}

