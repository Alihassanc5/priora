from django.core import signing

OAUTH_STATE_SALT = "priora-oauth-state"


def create_oauth_state(user_id: int, provider: str) -> str:
    return signing.dumps({"user_id": user_id, "provider": provider}, salt=OAUTH_STATE_SALT)


def verify_oauth_state(state: str, provider: str) -> int | None:
    try:
        data = signing.loads(state, salt=OAUTH_STATE_SALT, max_age=600)
        if data.get("provider") != provider:
            return None
        return data.get("user_id")
    except signing.BadSignature:
        return None
