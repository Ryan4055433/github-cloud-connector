from typing import Literal

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.github_client import GitHubAPIError, GitHubClient
from app.schemas import (
    CommitAuthor,
    CommitResponse,
    ErrorResponse,
    HealthResponse,
    IssueCreateRequest,
    IssueResponse,
    RepositoryResponse,
    RootResponse,
)

app = FastAPI(
    title="GitHub Cloud Connector",
    description="A simple backend connector that authenticates with GitHub and exposes useful REST actions.",
    version="1.0.0",
)


def get_github_client(settings: Settings = Depends(get_settings)) -> GitHubClient:
    return GitHubClient(settings)


@app.exception_handler(GitHubAPIError)
async def github_api_error_handler(_: Request, exc: GitHubAPIError) -> JSONResponse:
    payload = ErrorResponse(
        detail=exc.detail,
        github_status_code=exc.github_status_code,
        github_response=exc.github_response,
    )
    return JSONResponse(status_code=exc.status_code, content=payload.model_dump())


@app.get("/", response_model=RootResponse)
async def root() -> RootResponse:
    return RootResponse(
        message="GitHub Cloud Connector is running.",
        docs_url="/docs",
        health_url="/health",
        version=app.version,
    )


@app.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(status="ok", service=settings.app_name)


@app.get(
    "/repos",
    response_model=list[RepositoryResponse],
    responses={502: {"model": ErrorResponse}, 504: {"model": ErrorResponse}},
)
async def get_repositories(
    owner: str = Query(..., min_length=1, description="GitHub username or organization name"),
    owner_type: Literal["user", "org"] = Query(
        "user", description="Whether the owner is a user or an organization"
    ),
    client: GitHubClient = Depends(get_github_client),
) -> list[RepositoryResponse]:
    repositories = await client.list_repositories(owner=owner, owner_type=owner_type)
    return [RepositoryResponse.model_validate(repo) for repo in repositories]


@app.get(
    "/issues",
    response_model=list[IssueResponse],
    responses={502: {"model": ErrorResponse}, 504: {"model": ErrorResponse}},
)
async def get_issues(
    owner: str = Query(..., min_length=1),
    repo: str = Query(..., min_length=1),
    state: Literal["open", "closed", "all"] = Query("open"),
    client: GitHubClient = Depends(get_github_client),
) -> list[IssueResponse]:
    issues = await client.list_issues(owner=owner, repo=repo, state=state)
    return [
        IssueResponse(
            id=issue["id"],
            number=issue["number"],
            title=issue["title"],
            state=issue["state"],
            html_url=issue["html_url"],
        )
        for issue in issues
        if "pull_request" not in issue
    ]


@app.post(
    "/issues",
    response_model=IssueResponse,
    status_code=201,
    responses={502: {"model": ErrorResponse}, 504: {"model": ErrorResponse}},
)
async def create_issue(
    payload: IssueCreateRequest,
    client: GitHubClient = Depends(get_github_client),
) -> IssueResponse:
    issue = await client.create_issue(
        owner=payload.owner,
        repo=payload.repo,
        title=payload.title,
        body=payload.body,
    )
    return IssueResponse(
        id=issue["id"],
        number=issue["number"],
        title=issue["title"],
        state=issue["state"],
        html_url=issue["html_url"],
    )


@app.get(
    "/commits",
    response_model=list[CommitResponse],
    responses={502: {"model": ErrorResponse}, 504: {"model": ErrorResponse}},
)
async def get_commits(
    owner: str = Query(..., min_length=1),
    repo: str = Query(..., min_length=1),
    per_page: int = Query(10, ge=1, le=100),
    client: GitHubClient = Depends(get_github_client),
) -> list[CommitResponse]:
    commits = await client.list_commits(owner=owner, repo=repo, per_page=per_page)
    return [
        CommitResponse(
            sha=commit["sha"],
            message=commit["commit"]["message"],
            html_url=commit["html_url"],
            author=CommitAuthor.model_validate(commit["commit"].get("author", {})),
        )
        for commit in commits
    ]
