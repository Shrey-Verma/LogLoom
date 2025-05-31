import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.append(str(backend_dir))

from app.connections.github.app_connection import GitHubAppConnectionData


async def main():
    try:
        # Create GitHub App connection using your installation
        print("Connecting to GitHub using GitHub App...")
        connection = GitHubAppConnectionData.from_installation_id("68627705")
        print("✅ Successfully connected to GitHub App!")

        # First, let's see what repositories we have access to
        print("\nFetching accessible repositories...")
        repositories = connection.list_repositories()
        
        if not repositories:
            print("❌ No repositories found. Make sure your GitHub App is installed and has access to repositories.")
            return

        print(f"✅ Found {len(repositories)} accessible repositories:")
        for i, repo in enumerate(repositories, 1):
            print(f"  {i}. {repo.full_name} ({'private' if repo.private else 'public'})")

        # Let's use the first repository for testing PRs
        if repositories:
            test_repo = repositories[0]
            owner, repo_name = test_repo.full_name.split('/')
            
            print(f"\n🔍 Testing PR functionality with: {test_repo.full_name}")
            print(f"Description: {test_repo.description or 'No description'}")
            print(f"URL: {test_repo.html_url}")

            # Get repository details
            repository = connection.get_repository(owner, repo_name)
            print(f"\nRepository Details:")
            print(f"  Name: {repository.name}")
            print(f"  Full Name: {repository.full_name}")
            print(f"  Private: {'Yes' if repository.private else 'No'}")
            print(f"  Default Branch: {repository.default_branch}")
            print(f"  Clone URL: {repository.clone_url}")

            # Get all PRs
            print(f"\n📋 Fetching pull requests for {test_repo.full_name}...")
            prs = connection.get_pull_requests(owner, repo_name, state="all")

            if not prs:
                print("  No pull requests found in this repository.")
                
                # Try to create a test scenario
                print("\n💡 This repository has no PRs. You can:")
                print("  1. Create a PR in this repository to test the functionality")
                print("  2. Install the GitHub App on a repository that has PRs")
                print("  3. Check other accessible repositories")
                
                return

            # Print PR statistics
            open_prs = [pr for pr in prs if pr.state == "open"]
            closed_prs = [pr for pr in prs if pr.state == "closed"]
            merged_prs = [pr for pr in prs if pr.merged_at is not None]

            print(f"\n📊 PR Statistics:")
            print(f"  Total PRs: {len(prs)}")
            print(f"  Open PRs: {len(open_prs)}")
            print(f"  Closed PRs: {len(closed_prs)}")
            print(f"  Merged PRs: {len(merged_prs)}")

            # Print details of recent PRs (limit to 5 for readability)
            recent_prs = sorted(prs, key=lambda x: x.created_at, reverse=True)[:5]
            
            print(f"\n🔥 Most Recent Pull Requests (showing up to 5):")
            print("=" * 80)
            for pr in recent_prs:
                status_emoji = "🟢" if pr.state == "open" else ("🟣" if pr.merged_at else "🔴")
                print(f"{status_emoji} #{pr.number} - {pr.title}")
                print(f"   Author: {pr.user.login}")
                print(f"   Created: {pr.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"   State: {pr.state.upper()}")
                if pr.merged_at:
                    print(f"   Merged: {pr.merged_at.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"   Comments: {pr.comments}")
                print(f"   Changes: +{pr.additions} -{pr.deletions} ({pr.changed_files} files)")
                print(f"   URL: {pr.html_url}")
                print("-" * 80)

            # Get PRs created in the last 30 days
            month_ago = datetime.now() - timedelta(days=30)
            recent_prs_count = len([pr for pr in prs if pr.created_at > month_ago])
            print(f"\n📅 PRs created in the last 30 days: {recent_prs_count}")

            # Print PR activity metrics
            total_comments = sum(pr.comments for pr in prs)
            total_additions = sum(pr.additions for pr in prs)
            total_deletions = sum(pr.deletions for pr in prs)
            total_files_changed = sum(pr.changed_files for pr in prs)
            
            print(f"\n📈 Activity Metrics:")
            print(f"  Total comments across all PRs: {total_comments}")
            print(f"  Total lines added: +{total_additions}")
            print(f"  Total lines deleted: -{total_deletions}")
            print(f"  Total files changed: {total_files_changed}")

            # Test getting a specific PR (if any exist)
            if prs:
                test_pr = prs[0]
                print(f"\n🔍 Testing specific PR fetch: #{test_pr.number}")
                specific_pr = connection.get_pull_request(owner, repo_name, test_pr.number)
                print(f"  Successfully fetched PR #{specific_pr.number}: {specific_pr.title}")

        # Test connection health
        print(f"\n🏥 Testing connection health...")
        health = connection.check_connection_health()
        if health.healthy:
            print("✅ Connection is healthy!")
        else:
            print(f"❌ Connection issue: {health.error}")

    except Exception as e:
        print(f"❌ Error: {str(e)}")
        print("\n🔧 Troubleshooting tips:")
        print("  1. Make sure your .env file has the correct GitHub App credentials")
        print("  2. Verify your GitHub App is installed on repositories")
        print("  3. Check that your private key file exists and is readable")
        print("  4. Ensure your Installation ID is correct")


if __name__ == "__main__":
    print("🚀 GitHub App PR Reader Test")
    print("=" * 50)
    asyncio.run(main())
