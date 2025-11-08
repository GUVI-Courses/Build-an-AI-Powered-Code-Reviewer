# src/ai_reviewer.py
import os
from pathlib import Path
from typing import List, Dict
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def review_code_with_ai(code: str) -> str:
    prompt = f"""
    You are an AI Code Reviewer. Review the following Python code:

    ```python
    {code}
    ```

    Provide structured feedback with:
    - ✅ Good practices
    - ⚠️ Issues / Bugs
    - 💡 Suggestions for improvement
    """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an expert Python code reviewer."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
    )
    return response.choices[0].message.content


def ai_fix_suggestions(code: str, issues: List[Dict]) -> str:
    """
    Ask the LLM to propose concrete fix snippets for the issues found by pylint.
    Returns Markdown with patch-like blocks or code snippets.
    """
    issues_summary = "\n".join(
        f"- [{it.get('symbol','')} @ line {it.get('line','?')}] {it.get('message','')}"
        for it in issues
    ) or "(no issues)"

    prompt = f"""
    You are an AI pair programmer. Given this Python code and the list of static-analysis findings,
    propose concrete fixes. Where feasible, show a *minimal* corrected snippet or a unified diff.

    Code:
    ```python
    {code}
    ```

    Issues:
    {issues_summary}

    Output format (Markdown):
    - Short note for each issue
    - A corrected code snippet or a small unified diff
    - Keep suggestions safe & minimal
    """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a precise and safe Python fixer."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content
