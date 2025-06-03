from openai import OpenAI
from typing import Any
from datetime import datetime, timezone
from settings import settings


def flatten_json(data: dict[str, Any], parent_key: str = '', sep: str = '.') -> dict[str, Any]:
    """
    Flatten a nested dictionary/JSON structure into a flat dictionary with dot-notation keys.
    
    Args:
        data: The nested dictionary to flatten
        parent_key: The parent key for recursive calls
        sep: Separator to use between keys (default: '.')
    
    Returns:
        Flattened dictionary with dot-notation keys
    """
    items = []
    
    if isinstance(data, dict):
        for key, value in data.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else key
            
            if isinstance(value, dict):
                # Recursively flatten nested dictionaries
                items.extend(flatten_json(value, new_key, sep=sep).items())
            elif isinstance(value, list):
                # Handle lists by creating indexed keys
                for i, item in enumerate(value):
                    list_key = f"{new_key}{sep}{i}"
                    if isinstance(item, dict):
                        items.extend(flatten_json(item, list_key, sep=sep).items())
                    else:
                        items.append((list_key, str(item)))
                # Also add list length info
                items.append((f"{new_key}{sep}length", len(value)))
            else:
                # Convert all values to strings for LLM processing
                items.append((new_key, str(value)))
    
    return dict(items)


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

    # Flatten the JSON data before processing
    if data:
        flattened_data = flatten_json(data)
        print(f"🔄 JSON FLATTENING: Original structure has {len(str(data))} chars, flattened to {len(flattened_data)} keys")
        print(f"📊 FLATTENED KEYS SAMPLE: {list(flattened_data.keys())[:10]}...")  # Show first 10 keys
    else:
        flattened_data = {}

    # Create enhanced prompt based on available data
    if data and "detailed_prs" in data:
        # Enhanced prompt for detailed PR data with diffs
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing pull requests with their code changes.

FLATTENED DATA STRUCTURE (All nested JSON has been flattened with dot notation):
{flattened_data}

The data has been flattened from nested JSON structures. Key patterns:
- repository.* = Repository information  
- period_statistics.* = Statistics for this time period
- detailed_prs.N.* = Pull request N details (where N is index)
- detailed_prs.*.files.N.* = File N in a pull request
- week_data.* = Week-specific information
- context.* = Analysis context information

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

Use specific examples from the flattened data. Focus on insights that would be valuable for engineering managers, product managers, and technical stakeholders.

Keep the tone professional but conversational. Highlight trends, patterns, and notable achievements or concerns."""

    elif data and "commits" in data:
        # Enhanced prompt for detailed commit data with diffs
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing direct commits to the main branch.

FLATTENED DATA STRUCTURE (All nested JSON has been flattened with dot notation):
{flattened_data}

The data has been flattened from nested JSON structures. Key patterns:
- repository.* = Repository information
- period_statistics.* = Statistics for this time period  
- commits.N.* = Commit N details (where N is index)
- commits.*.files.N.* = File N in a commit
- week_data.* = Week-specific information
- context.* = Analysis context information

This analysis focuses on direct commits to the main branch (not pull requests), which often indicates:
- Hotfixes and urgent changes
- Direct development workflows
- Maintenance and cleanup work
- Small incremental improvements

Generate a comprehensive, human-readable narrative that explains:

1. **Development Activity Overview**: Summarize the commit activity and types of changes made directly to main branch
2. **Key Changes & Updates**: What specific changes, fixes, or improvements were committed
3. **Code Quality & Patterns**: Analyze commit messages, file types changed, and development patterns
4. **Development Workflow**: Insights about the team's development practices and commit discipline
5. **Technical Impact**: Assess the scope and impact of direct commits on the codebase
6. **Risk & Quality Assessment**: Evaluate commit quality, potential risks of direct commits, and areas of focus

Structure your output as a clear, engaging narrative suitable for:
- Development workflow reviews
- Code quality assessments
- Team process improvements
- Technical progress reports

Use specific examples from the flattened data. Focus on insights about development practices, code quality, and technical progress that would be valuable for engineering leads and technical managers.

Keep the tone professional but conversational. Highlight patterns in commit behavior, code quality indicators, and any concerns about development practices."""

    else:
        # Fallback prompt for basic data
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress.

FLATTENED DATA STRUCTURE (All nested JSON has been flattened with dot notation):
{flattened_data}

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
            temperature=0.7,
        )

        # Extract the response text
        ai_response = response.choices[0].message.content

        # Return structured response (keep original data structure in response)
        return {
            "status": "success",
            "data": data,  # Keep original nested structure for API consumers
            "flattened_data": flattened_data,  # Include flattened version for debugging
            "ai_summary": ai_response,
            "model": "gpt-4",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "token_usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "data": data,
            "flattened_data": flattened_data if 'flattened_data' in locals() else {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def get_sample_summary() -> dict[str, Any]:
    """Get a sample AI summary for testing purposes."""
    return generate_ai_summary()
