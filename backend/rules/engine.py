from dataclasses import dataclass, field


@dataclass
class MessageContext:
    source: str
    title: str
    body: str
    sender_name: str = ""
    sender_id: str = ""
    sender_email: str = ""
    is_dm: bool = False
    is_mention: bool = False
    channel_id: str = ""
    channel_name: str = ""


@dataclass
class RuleMatch:
    rule_type: str
    match_value: str
    boost: int


@dataclass
class RuleEvaluationResult:
    score: int = 0
    matched_rules: list = field(default_factory=list)


def evaluate_rules(user, context: MessageContext) -> RuleEvaluationResult:
    from rules.models import PriorityRule

    rules = PriorityRule.objects.filter(user=user, is_active=True)
    total = 0
    matched = []

    for rule in rules:
        boost = _match_rule(rule, context)
        if boost:
            total += boost
            matched.append(
                {
                    "rule_type": rule.rule_type,
                    "match_value": rule.match_value,
                    "boost": boost,
                }
            )

    return RuleEvaluationResult(score=min(total, 60), matched_rules=matched)


def _match_rule(rule, context: MessageContext) -> int:
    rt = rule.rule_type
    val = rule.match_value.lower().strip() if rule.match_value else ""

    if rt == "gmail_sender" and context.source == "gmail":
        if val and context.sender_email.lower() == val:
            return rule.priority_boost

    elif rt == "gmail_domain" and context.source == "gmail":
        if val and context.sender_email.lower().endswith(val.lstrip("@")):
            return rule.priority_boost

    elif rt == "slack_direct_mention" and context.source == "slack":
        if context.is_mention:
            return rule.priority_boost

    elif rt == "slack_dm" and context.source == "slack":
        if context.is_dm:
            return rule.priority_boost

    elif rt == "slack_channel" and context.source == "slack":
        if val and context.channel_id == rule.match_value:
            return rule.priority_boost

    elif rt == "slack_user" and context.source == "slack":
        if val and context.sender_id == rule.match_value:
            return rule.priority_boost

    elif rt == "keyword":
        haystack = f"{context.title} {context.body}".lower()
        if val and val in haystack:
            return rule.priority_boost

    return 0
