"""Small demo to check your API key works. Run: python try_llm.py"""

import asyncio
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

from llm_service import LLMServiceError, ask_for_json


class FilePick(BaseModel):
    files: list[str]
    reason: str


async def main():
    load_dotenv(Path(__file__).with_name(".env"))
    try:
        answer = await ask_for_json(
            instructions="Pick only the files needed for the task.",
            prompt=(
                "Task: Fix the login button.\n"
                "Files: README.md, src/UserList.jsx, src/Login.jsx, src/api/users.js"
            ),
            schema=FilePick,
        )
    except LLMServiceError as exc:
        print("Error:", exc.message)
        return

    print("Files: ", answer.files)
    print("Reason:", answer.reason)


if __name__ == "__main__":
    asyncio.run(main())
