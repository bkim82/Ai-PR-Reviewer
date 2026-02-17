import httpx
import json

import typer
from rich import print
from rich.prompt import Prompt
from rich.panel import Panel
from rich.syntax import Syntax

app = typer.Typer()
API_BASE = "http://127.0.0.1:8000"

@app.command()
def repos(per_page: int = 10):

    response = httpx.get(f"{API_BASE}/github/repositories")
    response.raise_for_status()
    repos = response.json()

    print(f"\n[bold]Repositories ({len(repos)})[/bold]\n")

    for repo in repos:
        visibility = "[red]PRIVATE[/red]" if repo["private"] else "[green]PUBLIC[/green]"

        print(f"[bold]{repo['full_name']}[/bold]")
        print(f"  {visibility}")
        print()

@app.command()
def prs(per_page: int = 10):

    name = Prompt.ask("Please enter the owner of the repository.", default="bkim82")
    repo = Prompt.ask("Please enter the repository name of the pull request you would like to list.", default="GTVS")

    response = httpx.get(f"{API_BASE}/github/repos/{name}/{repo}/pulls", params={"per_page": per_page})
    response.raise_for_status()

    pr_list = response.json()

    for each in pr_list:
        body = each["body"] or "(no description)"

        content = (
            f"[bold]Author:[/bold] {each['user']['login']}\n\n"\
            f"[bold]Title:[/bold] {each['title']}\n\n"
            f"[bold]Description:[/bold]\n{body}\n\n"
            f"[bold]Link:[/bold] {each['html_url']}"
        )

        print(Panel(content, title="Pull Request", expand=False))

@app.command()
def reviewPR(per_page: int = 10):

    name = Prompt.ask("Please enter the owner of the repository.", default="bkim82")
    repo = Prompt.ask("Please enter the repository name of the pull request you would like to list.", default="GTVS")

    response = httpx.get(f"{API_BASE}/github/repos/{name}/{repo}/pulls", params={"per_page": per_page})
    response.raise_for_status()

    pr_list = response.json()
    
    count = 0

    print(f"\n[bold]Pull Requests ({len(pr_list)})[/bold]\n")
    for each in pr_list:
        count += 1
        print(f"[bold]{count}. {each['title']}[/bold] by [italic]{each['user']['login']}[/italic]")

    print()
    
    pr = Prompt.ask("Enter the number of the pull request you would like to review.", choices=[str(i) for i in range(1, count + 1)])

    selected_pr = pr_list[int(pr) - 1]
    number = selected_pr["number"]

    review_response = httpx.get(f"{API_BASE}/github/repos/{name}/{repo}/pulls/{number}/files")

    review_prompt_lines = []

    SYSTEM_PROMPT = """
    You are a senior engineer doing a code review.

    Focus on:
    - correctness
    - security
    - performance
    - maintainability

    Rules:
    - Return concise, actionable feedback
    - Group feedback by file
    - Quote relevant code when helpful
    - Do NOT include markdown
    - Do NOT include explanations outside the schema
    - You MUST return valid JSON only

    Schema:
    {
    "summary": string,
    "overall_risk": "low" | "medium" | "high",
    "findings": [
        {
        "file": string,
        "severity": "blocker" | "warning" | "nit",
        "details": string,
        "suggestion": string
        }
    ]
    }
    """.strip()

    review_prompt_lines.append(SYSTEM_PROMPT)

    review_prompt_lines.append("## PR Context")
    review_prompt_lines.append(f"Title: {selected_pr['title']}")
    review_prompt_lines.append(f"Author: {selected_pr['user']['login']}")
    review_prompt_lines.append(f"Description:\n{selected_pr['body'] or '(no description)'}\n")

    review_prompt_lines.append("## Changed Files & Diffs")

    files = review_response.json()

    for file in files:
        review_prompt_lines.append(f"\nFILE: {file['filename']}")
        review_prompt_lines.append(f"Status: {file['status']}")
        review_prompt_lines.append(f"Changes: {file['changes']}")

        patch = file.get("patch")
        if patch:
            review_prompt_lines.append("Patch:")
            review_prompt_lines.append(patch)
        else:
            review_prompt_lines.append("Patch: (unavailable - likely binary or too large)")
    
    # print("[bold]Review Prompt:[/bold]\n")
    review_prompt = "\n".join(review_prompt_lines)
    # print(review_prompt)

    payload = {"prompt": review_prompt, "model": "gemini-3-flash-preview"}

    resp = httpx.post(f"{API_BASE}/llm/review", json=payload, timeout=300)
    resp.raise_for_status()

    resp_json = json.loads(resp.json()["review"])

    print(f"\n[bold]Summary of Review[/bold]\n{resp_json.get('summary', '')}\n")
    print(f"[bold]Overall Risk Level[/bold] {resp_json.get('overall_risk', 'unknown')}\n")

    findings = resp_json.get("findings", [])

    if not findings:
        print(Panel("[green]No findings.[/green]", title="AI PR Review", expand=False))
    else:
        for f in findings:
            file = f.get("file", "(unknown file)")
            severity = f.get("severity", "nit")
            title = f.get("title", "(no title)")
            details = f.get("details", "")
            suggestion = f.get("suggestion", "")

            content = (
                f"[bold]Severity:[/bold] {severity}\n"
                f"[bold]Title:[/bold] {title}\n\n"
                f"[bold]Details:[/bold]\n{details}\n\n"
                f"[bold]Suggestion:[/bold]\n{suggestion}"
            )

            print(Panel(content, title=file, expand=False))

@app.command()
def start():
    #Start the CLI

    print(
        Panel(
            "[bold]Choose an action[/bold]\n\n"
            "• repos — List repositories\n"
            "• prs   — List pull requests\n"
            "• review   — Review pull requests\n",
            title="AI PR Review",
            expand=False,
        )
    )

    command = Prompt.ask(
        "Enter command",
        choices=["repos", "prs", "review"]
    )

    if command == "repos":
        repos()
    
    elif command == "review":
        reviewPR()

    else:
        prs()

    



if __name__ == "__main__":
    app()