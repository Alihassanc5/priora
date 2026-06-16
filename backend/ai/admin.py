from django.conf import settings


def get_openrouter_info():
    """Return global OpenRouter configuration for admin/debug."""
    return {
        "model": settings.OPENROUTER_MODEL,
        "configured": bool(settings.OPENROUTER_API_KEY),
        "priority_threshold": settings.PRIORITY_THRESHOLD,
    }
