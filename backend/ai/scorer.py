import json
import logging
import re

import requests
from django.conf import settings

from rules.engine import MessageContext

logger = logging.getLogger(__name__)

TRIAGE_PROMPT = """You are a task triage assistant. Analyze the message and decide if it requires the recipient's action or attention.

Rules matched (signals only, not automatic priority):
{matched_rules}

Message source: {source}
From: {sender}
Subject/Title: {title}
Body:
{body}

IMPORTANT: Reject casual/social noise even when mention rules matched:
- Greetings: "hey", "how are you", "good morning", "what's up"
- Social chatter, emoji-only, "thanks!", "lol", "ok cool", "nice!"
- FYI with no ask, deadline, or decision needed

Respond with ONLY valid JSON (no markdown):
{{
  "is_actionable": true or false,
  "score": 0-40 (urgency/importance if actionable, else 0),
  "summary": "one line summary",
  "reason": "why prioritized or filtered",
  "suggested_action": "what to do, or empty string",
  "noise_category": null or "casual_greeting" or "social_chatter" or "fyi_only" or "acknowledgment"
}}"""


def triage_message(context: MessageContext, matched_rules: list) -> dict:
    if not settings.OPENROUTER_API_KEY:
        return _fallback_triage(context, matched_rules)

    rules_text = json.dumps(matched_rules) if matched_rules else "None"
    prompt = TRIAGE_PROMPT.format(
        matched_rules=rules_text,
        source=context.source,
        sender=context.sender_name or context.sender_email or context.sender_id,
        title=context.title,
        body=context.body[:3000],
    )

    try:
        response = requests.post(
            f"{settings.OPENROUTER_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": settings.FRONTEND_URL,
                "X-Title": "Priora",
            },
            json={
                "model": settings.OPENROUTER_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
            },
            timeout=30,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return _parse_triage_response(content)
    except Exception as exc:
        logger.exception("OpenRouter triage failed: %s", exc)
        return _fallback_triage(context, matched_rules)


def _parse_triage_response(content: str) -> dict:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\n?", "", content)
        content = re.sub(r"\n?```$", "", content)
    data = json.loads(content)
    return {
        "is_actionable": bool(data.get("is_actionable", False)),
        "score": max(0, min(40, int(data.get("score", 0)))),
        "summary": str(data.get("summary", ""))[:500],
        "reason": str(data.get("reason", ""))[:1000],
        "suggested_action": str(data.get("suggested_action", ""))[:500],
        "noise_category": data.get("noise_category") or "",
    }


CASUAL_PATTERNS = [
    r"^(hey|hi|hello|yo|sup)[\s!.,?]*$",
    r"how are you",
    r"good (morning|afternoon|evening|night)",
    r"what'?s up",
    r"^thanks?[!.]*$",
    r"^(ok|okay|cool|nice|lol|haha)[!.]*$",
    r"^[\U0001F300-\U0001FAFF\s]+$",
]


def _fallback_triage(context: MessageContext, matched_rules: list) -> dict:
    text = f"{context.title} {context.body}".lower().strip()
    for pattern in CASUAL_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return {
                "is_actionable": False,
                "score": 0,
                "summary": context.title[:200],
                "reason": "Casual or social message detected (offline rules)",
                "suggested_action": "",
                "noise_category": "casual_greeting",
            }

    base_score = 15 if matched_rules else 10
    if any(r.get("rule_type") == "slack_direct_mention" for r in matched_rules):
        if len(text) < 30:
            return {
                "is_actionable": False,
                "score": 0,
                "summary": context.title[:200],
                "reason": "Short mention with no clear action request",
                "suggested_action": "",
                "noise_category": "casual_greeting",
            }
        base_score = 25

    return {
        "is_actionable": True,
        "score": min(base_score, 40),
        "summary": context.title[:200],
        "reason": "Matched priority signals (AI unavailable, using fallback)",
        "suggested_action": "Review message",
        "noise_category": "",
    }
