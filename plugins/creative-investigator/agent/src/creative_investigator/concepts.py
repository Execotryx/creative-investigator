"""The random_concepts tool: outside concepts the model did not pick itself."""

import random
from pathlib import Path
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

CONCEPTS = sorted(
    {line.strip() for line in (Path(__file__).parent / "concepts.txt").read_text().splitlines() if line.strip()}
)
MAX_DRAW = 20


def draw(rng: random.Random, n: int) -> list[str]:
    """Return n distinct concepts; n is clamped to 1..MAX_DRAW."""
    return rng.sample(CONCEPTS, max(1, min(n, MAX_DRAW)))


def concepts_server(seed: int | None = None):
    rng = random.Random(seed)

    @tool(
        "random_concepts",
        "Draw concepts at random from a list spanning unrelated domains. "
        f"Use them as remote concepts for trisociation and distant-domain probes. n is 1 to {MAX_DRAW}.",
        {"n": int},
    )
    async def random_concepts(args: dict[str, Any]) -> dict[str, Any]:
        return {"content": [{"type": "text", "text": "\n".join(draw(rng, int(args["n"])))}]}

    return create_sdk_mcp_server(name="concepts", tools=[random_concepts])
