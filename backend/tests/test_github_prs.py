import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.append(str(backend_dir))

from app.connections.github.connection import GitConnectionData


async def main():
    # GitHub connection details
    connection = GitConnectionData(
        access_token="access_token", token_type="Bearer", scope="repo"
    )

    # Repository details
    owner = "Shrey-Verma"
    repo = "context-aware-app"

    try:
        # Get repository details
        repository = connection.get_repository(owner, repo)
        print(f"\nRepository: {repository.full_name}")
        print(f"Description: {repository.description}")
        print(f"URL: {repository.html_url}\n")

        # Get all PRs
        print("Fetching pull requests...")
        prs = connection.get_pull_requests(owner, repo, state="all")

        # Print PR statistics
        open_prs = [pr for pr in prs if pr.state == "open"]
        print(f"\nTotal PRs: {len(prs)}")
        print(f"Open PRs: {len(open_prs)}")

        # Print details of open PRs
        print("\nOpen Pull Requests:")
        print("-" * 50)
        for pr in open_prs:
            print(f"#{pr.number} - {pr.title}")
            print(f"Author: {pr.user.login}")
            print(f"Created: {pr.created_at}")
            print(f"Comments: {pr.comments}")
            print(
                f"Changes: +{pr.additions} -{pr.deletions} ({pr.changed_files} files)"
            )
            print(f"URL: {pr.html_url}")
            print("-" * 50)

        # Get PRs created in the last 7 days
        week_ago = datetime.now() - timedelta(days=7)
        recent_prs = [pr for pr in prs if pr.created_at > week_ago]
        print(f"\nPRs created in the last 7 days: {len(recent_prs)}")

        # Print PR activity metrics
        total_comments = sum(pr.comments for pr in prs)
        total_changes = sum(pr.additions + pr.deletions for pr in prs)
        print("\nActivity Metrics:")
        print(f"Total comments across all PRs: {total_comments}")
        print(f"Total lines changed: {total_changes}")

    except Exception as e:
        print(f"Error: {str(e)}")


if __name__ == "__main__":
    asyncio.run(main())
