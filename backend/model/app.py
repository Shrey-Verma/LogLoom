from openai import OpenAI
from typing import Dict, Any
from datetime import datetime, timezone
from settings import settings


def generate_ai_summary(data: Dict[str, Any] = None) -> Dict[str, Any]:
    """Generate an AI summary response.
    
    Args:
        data: Optional input data to include in the summary
        
    Returns:
        Dictionary containing AI summary and metadata
    """
    
    # Configure OpenAI API key
    OpenAI.api_key = settings.openai_api_key

    client = OpenAI()
    # Construct the prompt
    prompt = f"""I have some data:
    {data}
    
    You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing pull requests.

    Given the following pull request metadata and file diff descriptions, generate a comprehensive, human-readable narrative that explains:

        1. What is being changed or fixed.
        2. Why the change is being made (context or root issue).
        3. How the change has been implemented at a high level.
        4. What impact the change has on users or other systems.
        5. If applicable, highlight what makes this PR particularly clever, risky, or important.

        Structure your output like a story, suitable for sharing in internal product updates, stakeholder briefs, or changelogs. Use a conversational but clear tone. Avoid jargon unless it is necessary to explain the change."""

    try:
        # Make API call to ChatGPT
        response = client.responses.create(
            model="gpt-4.1",
            input=[
                {"role": "user", "content": prompt}
            ],
            # max_tokens=500,
            # temperature=0.7
        )
        
        # Extract the response text
        ai_response = response.output_text
        
        # Return structured response
        return {
            "status": "success",
            "data": data,
            "ai_summary": ai_response,
            "model": "gpt-4.1",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


def get_sample_summary() -> Dict[str, Any]:
    """Get a sample AI summary for testing purposes."""
    return generate_ai_summary()