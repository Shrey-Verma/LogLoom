from openai import OpenAI
from typing import Any
from datetime import datetime, timezone
from settings import settings


def generate_ai_summary(data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generate an AI summary response with enhanced PR analysis.

    Args:
        data: Input data containing repository info, statistics, and detailed PR data

    Returns:
        Dictionary containing AI summary and metadata
    """

    # Configure OpenAI API key
    OpenAI.api_key = settings.openai_api_key

    client = OpenAI()
    
    # Create enhanced prompt based on available data
    if data and "detailed_prs" in data:
        # Enhanced prompt for detailed PR data with diffs
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing pull requests with their code changes.

REPOSITORY INFORMATION:
{data.get('repository', {})}

PERIOD STATISTICS:
{data.get('period_statistics', {})}

DETAILED PULL REQUESTS WITH CODE CHANGES:
{data.get('detailed_prs', [])}

Generate a comprehensive, human-readable narrative that explains:

1. **Development Activity Overview**: Summarize the volume and types of changes in this period
2. **Key Features & Changes**: What major features, fixes, or improvements were implemented
3. **Code Quality & Patterns**: Analyze the types of files changed, code patterns, and development practices observed
4. **Team Collaboration**: Insights from PR comments, review patterns, and collaboration indicators
5. **Technical Impact**: Assess the scope and impact of changes on the codebase
6. **Risk Assessment**: Identify any potentially risky changes or areas requiring attention

Structure your output as a clear, engaging narrative suitable for:
- Internal product updates
- Stakeholder briefs  
- Team retrospectives
- Technical changelogs

Use specific examples from the PRs and code changes. Focus on insights that would be valuable for engineering managers, product managers, and technical stakeholders.

Keep the tone professional but conversational. Highlight trends, patterns, and notable achievements or concerns."""

    else:
        # Fallback prompt for basic data
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress.

DATA PROVIDED:
{data}

Generate a comprehensive summary that explains:

1. What development activity occurred during this period
2. Key changes or improvements made
3. Overall project health and progress indicators
4. Any notable patterns or insights

Structure your output as a clear narrative suitable for internal updates and stakeholder communications.

Use a conversational but professional tone. Focus on actionable insights and meaningful progress indicators."""

    try:
        # Make API call to ChatGPT
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7
        )

        # Extract the response text
        ai_response = response.choices[0].message.content

        # Return structured response
        return {
            "status": "success",
            "data": data,
            "ai_summary": ai_response,
            "model": "gpt-4",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "token_usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def get_sample_summary() -> dict[str, Any]:
    """Get a sample AI summary for testing purposes."""
    return generate_ai_summary()
