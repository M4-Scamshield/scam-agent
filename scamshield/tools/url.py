"""Google Safe Browsing v5 URL 조회. 대상 사이트에는 접속하지 않는다."""

import json
import os
import re
from threading import Lock
from typing import Protocol
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from google.protobuf.json_format import MessageToDict
from google.protobuf.message import DecodeError

from scamshield.urls import normalize_url
from scamshield.state import URLToolResult
from scamshield.tools.mock import mock_check_url
from scamshield.tools.safe_browsing_pb2 import SearchUrlsResponse

ENDPOINT = "https://safebrowsing.googleapis.com/v5/urls:search"
TIMEOUT_S = 10
MAX_CACHE_SIZE = 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # 인증 헤더는 Google의 고정 endpoint에만 보낸다.
        raise HTTPError(req.full_url, code, "redirect refused", headers, fp)


def _error(detail: str) -> dict:
    return {"status": "error", "detail": detail, "is_mock": False}


class SafeBrowsingClient:
    def __init__(self, *, opener=None, clock=None):
        self.opener = opener or build_opener(_NoRedirect())
        self.clock = clock or time.time
        self._cache: dict[tuple[str, str], dict] = {}
        self._lock = Lock()

    def check(self, url: str) -> dict:
        try:
            url = normalize_url(url.strip() if isinstance(url, str) else url)
        except (ValueError, UnicodeError):
            return _error("HTTP(S) URL 형식이 올바르지 않아 조회하지 못했습니다.")
        key = os.environ.get("SAFE_BROWSING_API_KEY", "").strip() or os.environ.get("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()
        if not key:
            return _error("SAFE_BROWSING_API_KEY가 설정되지 않아 URL을 조회하지 못했습니다.")
        cache_key = (key, url)
        with self._lock:
            cached = self._cache.get(cache_key)
            if cached and cached["cache_expires_at"] > self.clock():
                return dict(cached)
        request = Request(ENDPOINT + "?" + urlencode({"urls": url}), headers={"X-Goog-Api-Key": key, "Accept": "application/x-protobuf"})
        try:
            with self.opener.open(request, timeout=TIMEOUT_S) as response:
                if response.status != 200:
                    return _error("Google Safe Browsing 조회에 실패했습니다.")
                body = response.read()
                content_type = response.headers.get("Content-Type", "").split(";")[0].strip()
                if content_type == "application/x-protobuf":
                    payload = MessageToDict(SearchUrlsResponse.FromString(body))
                elif content_type == "application/json":
                    payload = json.loads(body)
                else:
                    return _error("Google Safe Browsing 응답 형식이 올바르지 않습니다.")
        except HTTPError as exc:
            if exc.code in (401, 403):
                return _error("Google Safe Browsing 인증 또는 API 사용 권한을 확인해야 합니다.")
            if exc.code == 429:
                return _error("Google Safe Browsing 조회 한도를 초과했습니다. 나중에 다시 확인해야 합니다.")
            return _error("Google Safe Browsing 조회에 실패했습니다.")
        except (URLError, OSError, TimeoutError):
            return _error("Google Safe Browsing 통신에 실패했습니다. 다시 확인해야 합니다.")
        except (ValueError, UnicodeError, DecodeError):
            return _error("Google Safe Browsing 응답 형식이 올바르지 않습니다.")
        try:
            if not isinstance(payload, dict) or "error" in payload:
                raise ValueError("invalid response")
            duration = payload.get("cacheDuration")
            if not isinstance(duration, str) or not re.fullmatch(r"\d+(?:\.\d{1,9})?s", duration):
                raise ValueError("invalid cache duration")
            ttl = float(duration[:-1])
            if not 0 <= ttl < float("inf"):
                raise ValueError("invalid cache duration")
            threats = payload.get("threats", [])
            if not isinstance(threats, list):
                raise ValueError("invalid threats")
            types = set()
            for threat in threats:
                if not isinstance(threat, dict) or not isinstance(threat.get("url"), str) or not threat["url"]:
                    raise ValueError("invalid threat")
                values = threat.get("threatTypes")
                if not isinstance(values, list) or not values or any(not isinstance(value, str) or not value for value in values):
                    raise ValueError("invalid threat types")
                types.update(values)
            result = {
                "status": "flagged" if threats else "not_found",
                "detail": "Google Safe Browsing 위험 목록에서 조회되었습니다: " + ", ".join(sorted(types)) + "." if threats else
                          "Google Safe Browsing 위험 목록에서 조회되지 않았습니다. 안전하다는 뜻은 아닙니다.",
                "is_mock": False,
                "cache_expires_at": self.clock() + ttl,
            }
        except (ValueError, OverflowError):
            return _error("Google Safe Browsing 응답 형식이 올바르지 않습니다.")
        with self._lock:
            self._cache = {k: v for k, v in self._cache.items() if v["cache_expires_at"] > self.clock()}
            if len(self._cache) >= MAX_CACHE_SIZE:
                self._cache.pop(next(iter(self._cache)))
            self._cache[cache_key] = dict(result)
        return result


_client = SafeBrowsingClient()


def check_url(url: str) -> dict:
    return _client.check(url)


class URLLookup(Protocol):
    def check(self, url: str) -> URLToolResult:
        ...


class MockURLLookup:
    """offline 전용 고정 목록. 네트워크·DNS 조회 없음."""

    is_mock = True

    def check(self, url: str) -> URLToolResult:
        return URLToolResult(**mock_check_url(url), is_mock=True)


class SafeBrowsingURLLookup:
    is_mock = False

    def check(self, url: str) -> URLToolResult:
        return URLToolResult.model_validate(check_url(url))
