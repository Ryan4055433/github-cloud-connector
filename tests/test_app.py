from fastapi.testclient import TestClient

from app.github_client import GitHubAPIError
from app.main import app, get_github_client


class FakeGitHubClient:
    async def list_repositories(self, owner: str, owner_type: str):
        return [
            {
                "id": 1,
                "name": "demo-repo",
                "full_name": f"{owner}/demo-repo",
                "private": False,
                "html_url": "https://github.com/example/demo-repo",
                "description": "Demo repository",
            }
        ]

    async def list_issues(self, owner: str, repo: str, state: str):
        return [
            {
                "id": 11,
                "number": 7,
                "title": "Bug report",
                "state": state,
                "html_url": f"https://github.com/{owner}/{repo}/issues/7",
            },
            {
                "id": 12,
                "number": 8,
                "title": "PR masquerading as issue",
                "state": state,
                "html_url": f"https://github.com/{owner}/{repo}/pull/8",
                "pull_request": {"url": "https://api.github.com/repos/example/pulls/8"},
            },
        ]

    async def create_issue(self, owner: str, repo: str, title: str, body: str | None):
        return {
            "id": 99,
            "number": 21,
            "title": title,
            "state": "open",
            "html_url": f"https://github.com/{owner}/{repo}/issues/21",
        }

    async def list_commits(self, owner: str, repo: str, per_page: int):
        return [
            {
                "sha": "abc123",
                "html_url": f"https://github.com/{owner}/{repo}/commit/abc123",
                "commit": {
                    "message": "Initial commit",
                    "author": {
                        "name": "Codex",
                        "email": "codex@example.com",
                        "date": "2026-04-03T00:00:00Z",
                    },
                },
            }
        ]


class ErrorGitHubClient:
    async def list_repositories(self, owner: str, owner_type: str):
        raise GitHubAPIError(
            status_code=404,
            detail="Not Found",
            github_status_code=404,
            github_response={"message": "Not Found"},
        )


def override_client() -> FakeGitHubClient:
    return FakeGitHubClient()


client = TestClient(app)


def setup_function() -> None:
    app.dependency_overrides[get_github_client] = override_client


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_root_returns_service_metadata() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["docs_url"] == "/docs"


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_repos_endpoint_returns_repository_list() -> None:
    response = client.get("/repos", params={"owner": "octocat", "owner_type": "user"})

    assert response.status_code == 200
    assert response.json()[0]["full_name"] == "octocat/demo-repo"


def test_issues_endpoint_filters_pull_requests() -> None:
    response = client.get("/issues", params={"owner": "octocat", "repo": "Hello-World"})

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["number"] == 7


def test_create_issue_endpoint_returns_created_issue() -> None:
    response = client.post(
        "/issues",
        json={
            "owner": "octocat",
            "repo": "Hello-World",
            "title": "Test issue",
            "body": "Created by test",
        },
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Test issue"


def test_commits_endpoint_returns_commit_data() -> None:
    response = client.get("/commits", params={"owner": "octocat", "repo": "Hello-World"})

    assert response.status_code == 200
    assert response.json()[0]["sha"] == "abc123"


def test_invalid_commit_page_size_is_rejected() -> None:
    response = client.get(
        "/commits",
        params={"owner": "octocat", "repo": "Hello-World", "per_page": 101},
    )

    assert response.status_code == 422


def test_github_errors_are_translated_to_api_response() -> None:
    app.dependency_overrides[get_github_client] = ErrorGitHubClient

    response = client.get("/repos", params={"owner": "missing-user", "owner_type": "user"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Not Found"
    assert response.json()["github_status_code"] == 404
