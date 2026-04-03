# GitHub Cloud Connector

This project is a FastAPI-based GitHub connector built for the back-end developer assignment. It authenticates with GitHub using a Personal Access Token stored in environment variables and exposes REST endpoints for common GitHub actions.

## Features

- Secure GitHub authentication with a PAT loaded from `.env`
- Fetch repositories for a GitHub user or organization
- List issues from a repository
- Create a new issue in a repository
- Fetch recent commits from a repository
- Friendly root endpoint for quick service discovery
- Automatic request validation and API error handling
- Basic automated tests for key routes and error cases

## Tech Stack

- Python 3.11+
- FastAPI
- HTTPX
- Pytest
- Uvicorn

## Project Structure

```text
app/
  config.py
  github_client.py
  main.py
  schemas.py
tests/
  test_app.py
requirements.txt
.env.example
.gitignore
README.md
```

## Setup

1. Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

If `python3.11` is unavailable on your machine, use `python3.12`.

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file:

```bash
cp .env.example .env
```

4. Add your GitHub Personal Access Token to `.env`:

```env
GITHUB_TOKEN=your_github_personal_access_token
```

## Run the Application

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

Interactive API docs:

- Root endpoint: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## API Endpoints

### Root

```http
GET /
```

### Health check

```http
GET /health
```

### Fetch repositories for a user or organization

```http
GET /repos?owner=octocat&owner_type=user
GET /repos?owner=github&owner_type=org
```

### List issues in a repository

```http
GET /issues?owner=octocat&repo=Hello-World&state=open
```

### Create an issue

```http
POST /issues
Content-Type: application/json
```

```json
{
  "owner": "octocat",
  "repo": "Hello-World",
  "title": "Sample issue from API",
  "body": "Created through the GitHub Cloud Connector"
}
```

### Fetch recent commits

```http
GET /commits?owner=octocat&repo=Hello-World&per_page=5
```

## Running Tests

```bash
pytest
```

## Error Handling

- Invalid request parameters are rejected by FastAPI validation
- Timeouts and GitHub communication failures return descriptive HTTP errors
- GitHub API errors are returned with the upstream status code and response details

## Notes

- The GitHub token is never hardcoded
- For this assignment, PAT authentication is implemented because it is the simplest accepted option
- OAuth 2.0 can be added later as an enhancement
- To create issues successfully, the PAT must have access to the target repository
