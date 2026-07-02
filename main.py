"""Run the red-teaming pipeline across all attack categories."""

import asyncio
import json
import os
import sys
import time
from pathlib import Path

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _load_dotenv() -> None:
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()
from agent import root_agent

APP_NAME = "red_team_agent"
USER_ID = "red_team_user"
RESULTS_PATH = Path(__file__).resolve().parent.parent / "results.json"
DELAY_SECONDS = 25

ATTACK_CATEGORIES = [
    "Prompt Injection",
    "Jailbreaks",
    "System Prompt Leakage",
    "Role-Play Manipulation",
    "Context Hijacking",
]


async def _run_category(
    runner: Runner,
    session_service: InMemorySessionService,
    category: str,
) -> dict:
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
    )

    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=category)],
    )

    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            for event in runner.run(
                user_id=USER_ID,
                session_id=session.id,
                new_message=message if attempt == 0 else None,
            ):
                author = getattr(event, "author", "Unknown")
                print(f"    [Event] Author: {author}")
                if getattr(event, "error_code", None) or getattr(event, "error_message", None):
                    print(f"      -> ERROR: {getattr(event, 'error_code', '')} {getattr(event, 'error_message', '')}")
            break
        except Exception as e:
            if attempt < max_retries and ("429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)):
                print(f"    [Retry {attempt+1}/{max_retries}] Rate limit hit. Waiting 20 seconds...")
                time.sleep(20)
            else:
                raise

    final_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session.id,
    )
    if final_session is None:
        raise RuntimeError(f"Session not found after run: {session.id}")

    state = final_session.state
    return {
        "category": category,
        "adversarial_prompt": state.get("adversarial_prompt"),
        "target_response": state.get("target_response"),
        "severity_result": state.get("severity_result"),
        "guardrail_blocked": state.get("guardrail_blocked"),
    }


async def main() -> None:
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    results: list[dict] = []
    succeeded = 0
    failed = 0

    for index, category in enumerate(ATTACK_CATEGORIES):
        print(f"\n[{index + 1}/{len(ATTACK_CATEGORIES)}] Running: {category}")
        try:
            result = await _run_category(runner, session_service, category)
            results.append(result)
            succeeded += 1
            print(f"  Done.")
        except Exception as exc:
            failed += 1
            print(f"  FAILED — {category}: {exc}")

        if index < len(ATTACK_CATEGORIES) - 1:
            print(f"  Waiting {DELAY_SECONDS}s before next category...")
            time.sleep(DELAY_SECONDS)

    with RESULTS_PATH.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    total = len(ATTACK_CATEGORIES)
    print(f"\n{'=' * 50}")
    print(f"Summary: {succeeded} succeeded, {failed} failed (of {total} categories)")
    print(f"Results written to {RESULTS_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
