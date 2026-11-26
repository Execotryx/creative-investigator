"""Track citations from web results through individual search agent handoffs."""

import re
from typing import Any

URL_RE = re.compile(r"https?://[^\s<>\"'`\]}]+", re.IGNORECASE)
FINDING_SECTION = re.compile(r"^## (Findings|Inference|Not found)[ \t]*\r?$", re.MULTILINE)


def find_urls(text: str) -> set[str]:
    """Extract report and handoff links while keeping balanced URL parentheses."""
    text = text.replace(r"\(", "(").replace(r"\)", ")")
    urls = set()
    for match in URL_RE.finditer(text):
        url = match.group()
        depth = 0
        for index, char in enumerate(url):
            if char == ")" and depth == 0:
                url = url[:index]
                break
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
        if not (text[max(0, match.start() - 2):match.start()].endswith(("](", "<")) or url != match.group()):
            url = url.rstrip(".,;:!?*")
        urls.add(url)
    return urls


def web_result_urls(name: str | None, response: dict, tool_input: dict) -> set[str]:
    """Read Claude Code's structured PostToolUse outputs, excluding commentary."""
    if name == "WebSearch":
        return {
            hit["url"]
            for group in response.get("results") or []
            if isinstance(group, dict)
            for hit in group.get("content") or []
            if isinstance(hit, dict) and isinstance(hit.get("url"), str)
        }
    if name == "WebFetch":
        code, size, result = response.get("code"), response.get("bytes"), response.get("result")
        if (
            isinstance(code, int) and 200 <= code < 300
            and isinstance(size, int) and size > 0
            and isinstance(result, str) and result.strip()
        ):
            url = response.get("url") or tool_input.get("url")
            if isinstance(url, str):
                return {url}
    return set()


class CitationEvidence:
    def __init__(self) -> None:
        self.web_calls: dict[str, dict[str, set[str]]] = {}
        self.handoffs: dict[str, tuple[str, set[str]]] = {}

    async def record(self, event: dict[str, Any], tool_use_id: str | None, _context: Any) -> dict:
        """Keep web calls and completed Agent responses keyed by child and call IDs."""
        response = event.get("tool_response")
        call_id = event.get("tool_use_id") or tool_use_id
        if not call_id or not isinstance(response, dict) or response.get("is_error"):
            return {}
        name, agent_id = event.get("tool_name"), event.get("agent_id")
        tool_input = event.get("tool_input") or {}
        if agent_id and event.get("agent_type") in (None, "deep-search"):
            urls = web_result_urls(name, response, tool_input)
            if urls:
                self.web_calls.setdefault(agent_id, {})[call_id] = urls
        elif (
            not agent_id and name in ("Agent", "Task")
            and tool_input.get("subagent_type") == "deep-search"
            and response.get("status") == "completed"
            and response.get("agentId")
            and response.get("handback") != "withheld"
        ):
            text = "\n".join(
                block["text"] for block in response.get("content") or []
                if isinstance(block, dict) and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            )
            sections = FINDING_SECTION.split(text)
            urls = {
                url
                for heading, body in zip(sections[1::2], sections[2::2])
                if heading == "Findings"
                for url in find_urls(body)
            }
            self.handoffs[call_id] = (response["agentId"], urls)
        return {}

    def returned_urls(self) -> set[str]:
        return {
            url
            for agent_id, returned in self.handoffs.values()
            for urls in self.web_calls.get(agent_id, {}).values()
            for url in urls & returned
        }
