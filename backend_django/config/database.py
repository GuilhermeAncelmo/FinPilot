import os
from urllib.parse import parse_qs, unquote, urlsplit


def database_settings():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "finpilot"),
            "USER": os.environ.get("POSTGRES_USER", "finpilot"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", ""),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
            "OPTIONS": {
                "connect_timeout": 5 if os.environ.get("VERCEL") == "1" else 2,
                **({"sslmode": os.environ["POSTGRES_SSLMODE"]} if os.environ.get("POSTGRES_SSLMODE") else {}),
            },
        }

    parsed = urlsplit(database_url)
    if parsed.scheme not in ("postgres", "postgresql") or not all(
        (parsed.hostname, parsed.username, parsed.password, parsed.path.strip("/"))
    ):
        raise ValueError("DATABASE_URL deve ser uma URL PostgreSQL completa.")

    parameters = parse_qs(parsed.query)
    options = {"connect_timeout": 5, "sslmode": parameters.get("sslmode", ["require"])[0]}
    if "channel_binding" in parameters:
        options["channel_binding"] = parameters["channel_binding"][0]

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username),
        "PASSWORD": unquote(parsed.password),
        "HOST": parsed.hostname,
        "PORT": str(parsed.port or 5432),
        "OPTIONS": options,
    }
