"""Command line: creative-investigator "<question>" [options]."""

import argparse
import asyncio
import math
import os
import re
from datetime import datetime
from pathlib import Path

from .agent import KEY_VAR, Settings, investigate, log

MODES = ("practical", "balanced", "speculative")
CREDENTIAL_VARS = (KEY_VAR, "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")


def positive_int(value: str) -> int:
    if int(value) < 1:  # argparse reports a ValueError as a usage error
        raise argparse.ArgumentTypeError("must be at least 1")
    return int(value)


def positive_float(value: str) -> float:
    budget = float(value)
    if not math.isfinite(budget) or budget <= 0:
        raise argparse.ArgumentTypeError("must be finite and above 0")
    return budget


def parse_args(argv: list[str] | None = None) -> Settings:
    defaults = Settings(question="", out_dir=Path())
    parser = argparse.ArgumentParser(
        prog="creative-investigator",
        description="Investigate a question creatively, building the report only from what search subagents return.",
    )
    parser.add_argument("question")
    parser.add_argument("--out", type=Path, help="output directory (default: ./investigations/<slug>-<time>)")
    parser.add_argument("--rounds", type=positive_int, default=defaults.rounds)
    parser.add_argument("--mode", choices=MODES, default=defaults.mode)
    parser.add_argument("--budget-usd", type=positive_float, default=defaults.budget_usd)
    parser.add_argument("--model", default=defaults.model)
    parser.add_argument("--search-model", default=defaults.search_model)
    parser.add_argument("--seed", type=int, help="seed for random_concepts, for reproducible draws")
    args = parser.parse_args(argv)
    return Settings(
        question=args.question,
        out_dir=args.out or default_out_dir(args.question),
        rounds=args.rounds,
        mode=args.mode,
        budget_usd=args.budget_usd,
        model=args.model,
        search_model=args.search_model,
        seed=args.seed,
        unique_out_dir=args.out is None,
    )


def default_out_dir(question: str, now: datetime | None = None) -> Path:
    slug = re.sub(r"[^a-z0-9]+", "-", question.lower()).strip("-")[:50].rstrip("-") or "question"
    return Path("investigations") / f"{slug}-{(now or datetime.now()):%Y%m%d-%H%M%S}"


def main(argv: list[str] | None = None) -> int:
    settings = parse_args(argv)
    if not any(os.environ.get(name) for name in CREDENTIAL_VARS):
        log(
            f"error: no Anthropic credential found. Set {KEY_VAR} to your Anthropic API key in the environment "
            "that launches your host app or shell, then restart the host if it is already running."
        )
        return 2
    try:
        return asyncio.run(investigate(settings))
    except Exception as error:  # the SDK's own errors and anything else that ends the run
        log(f"error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
