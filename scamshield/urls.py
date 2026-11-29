"""채팅 추출기와 조회 도구가 공유하는 HTTP(S) URL 정규화."""

import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit


def normalize_url(value: str) -> str:
    if not isinstance(value, str) or not value or any(c.isspace() or ord(c) < 32 for c in value) or "\\" in value:
        raise ValueError("invalid URL")
    parsed = urlsplit(value if "://" in value else "https://" + value)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise ValueError("invalid URL")
    host = parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if len(host) > 253 or "." not in host or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in host.split(".")
        ):
            raise ValueError("invalid URL host")
    if ":" in host:
        host = "[" + host + "]"
    port = parsed.port
    scheme = parsed.scheme.lower()
    if port is not None and (scheme, port) not in (("http", 80), ("https", 443)):
        host += f":{port}"
    # 경로·query는 뜻을 바꿀 수 있어 보존한다. fragment는 서버 조회에서 제외한다.
    return urlunsplit((scheme, host, parsed.path or "/", parsed.query, ""))
