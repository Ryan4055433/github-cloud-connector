from typing import Any

from pydantic import BaseModel, Field


class RootResponse(BaseModel):
    message: str
    docs_url: str
    health_url: str
    version: str


class RepositoryResponse(BaseModel):
    id: int
    name: str
    full_name: str
    private: bool
    html_url: str
    description: str | None = None


class IssueCreateRequest(BaseModel):
    owner: str = Field(..., min_length=1)
    repo: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    body: str | None = None


class IssueResponse(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str


class CommitAuthor(BaseModel):
    name: str | None = None
    email: str | None = None
    date: str | None = None


class CommitResponse(BaseModel):
    sha: str
    message: str
    html_url: str
    author: CommitAuthor | None = None


class HealthResponse(BaseModel):
    status: str
    service: str


class ErrorResponse(BaseModel):
    detail: str
    github_status_code: int | None = None
    github_response: dict[str, Any] | None = None
