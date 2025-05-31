#!/usr/bin/env python3

import requests


def test_auth_scenarios():
    """Test different authentication scenarios for the GitHub API."""

    base_url = "http://localhost:5000"

    print("Testing GitHub API Authentication Scenarios")
    print("=" * 50)

    # Test 1: Valid authentication (should return 200)
    print("\n1. Testing with valid GitHub access...")
    try:
        response = requests.get(f"{base_url}/github/app/repositories")
        print(f"   Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Repositories found: {data['total_count']}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Network Error: {e}")

    # Test 2: Test repository details
    print("\n2. Testing repository details...")
    try:
        response = requests.get(
            f"{base_url}/github/app/repositories/Shrey-Verma/Fair-AI/details"
        )
        print(f"   Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Repository: {data['repository']['full_name']}")
            print(f"   Total PRs: {data['statistics']['total_prs']}")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Network Error: {e}")

    # Test 3: Test non-existent repository (should return 404)
    print("\n3. Testing non-existent repository...")
    try:
        response = requests.get(
            f"{base_url}/github/app/repositories/nonexistent/repo/details"
        )
        print(f"   Status Code: {response.status_code}")
        print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   Network Error: {e}")


if __name__ == "__main__":
    test_auth_scenarios()
