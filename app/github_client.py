from __future__ import annotations

from typing import Any

import httpx
from fastapi import status

from app.config import Settings


class GitHubAPIError(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        detail: str,
        github_status_code: int | None = None,
        github_response: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.detail = detail
        self.github_status_code = github_status_code
        self.github_response = github_response
        super().__init__(detail)


class GitHubClient:
    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.github_base_url.rstrip("/")
        self._headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {settings.github_token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        self._timeout = settings.github_timeout_seconds

    async def list_repositories(self, owner: str, owner_type: str) -> list[dict[str, Any]]:
        endpoint = f"/users/{owner}/repos" if owner_type == "user" else f"/orgs/{owner}/repos"
        return await self._request("GET", endpoint)

    async def list_issues(self, owner: str, repo: str, state: str) -> list[dict[str, Any]]:
        return await self._request(
            "GET",
            f"/repos/{owner}/{repo}/issues",
            params={"state": state},
        )

    async def create_issue(self, owner: str, repo: str, title: str, body: str | None) -> dict[str, Any]:
        payload = {"title": title, "body": body}
        return await self._request("POST", f"/repos/{owner}/{repo}/issues", json=payload)

    async def list_commits(self, owner: str, repo: str, per_page: int) -> list[dict[str, Any]]:
        return await self._request(
            "GET",
            f"/repos/{owner}/{repo}/commits",
            params={"per_page": per_page},
        )

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self._base_url}{endpoint}"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=self._headers,
                    params=params,
                    json=json,
                )
        except httpx.TimeoutException as exc:
            raise GitHubAPIError(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Timed out while contacting GitHub.",
            ) from exc
        except httpx.HTTPError as exc:
            raise GitHubAPIError(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to communicate with GitHub.",
            ) from exc

        if response.is_success:
            return response.json()

        github_payload: dict[str, Any] | None
        try:
            github_payload = response.json()
        except ValueError:
            github_payload = {"message": response.text}

        raise GitHubAPIError(
            status_code=response.status_code,
            detail=github_payload.get("message", "GitHub request failed."),
            github_status_code=response.status_code,
            github_response=github_payload,
        )
