from fastapi import FastAPI
import os
import httpx
from dotenv import load_dotenv

from pydantic import BaseModel
from app.llm_gemini import gemini_review

app = FastAPI()
load_dotenv()

@app.get("/health")
def health():
    return {"status": "ok",
            "message": "Service is running smoothly."}

@app.get("/github/me")
async def authenticate():
    api_key = os.getenv("GITHUB_TOKEN")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.github.com/user", headers=headers)
        
        
    return response.json()

@app.get("/github/repositories")
async def list_repositories():
    api_key = os.getenv("GITHUB_TOKEN")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "X-GitHub-Api-Version": "2022-11-28",
        "Accept": "application/vnd.github+json",
    }

    params={"visibility": "private"}

    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.github.com/user/repos", headers=headers, params=params)
    
    return response.json()


@app.get("/github/repos/{owner}/{repo}/pulls")
async def list_pulls(owner: str, repo: str, state: str = "open", per_page: int = 20):
    token = os.getenv("GITHUB_TOKEN")
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    params = {"state": state, "per_page": per_page}

    async with httpx.AsyncClient() as client:
        r = await client.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls",
            headers=headers,
            params=params,
        )
        return r.json()

@app.get("/github/repos/{owner}/{repo}/pulls/{pull_number}/files")
async def pr_files(owner: str, repo: str, pull_number: int, per_page: int = 20):
    token = os.getenv("GITHUB_TOKEN")
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    params = {"per_page": per_page}

    async with httpx.AsyncClient() as client:
        r = await client.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pull_number}/files",
            headers=headers,
            params=params,
        )
        return r.json()

class ReviewRequest(BaseModel):
    prompt: str
    model: str | None = None

@app.post("/llm/review")
def llm_review(req: ReviewRequest):
    text = gemini_review(req.prompt, model=req.model or "gemini-3-flash-preview")
    return {"review": text}