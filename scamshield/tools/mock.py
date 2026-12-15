"""고정 목록 Mock 도구. 실제 Google URL 조회와 별도로 유지한다.

결과 status는 flagged(위험으로 조회됨), not_found(조회 대상 없음), error(조회 실패)다.
not_found는 안전하다는 뜻이 아니다.
"""

import re
from urllib.parse import urlsplit

# 지어낸 예시 값과, 공개 자료에서 가져온 실제 사례 값을 함께 둔다.
FRAUD_ACCOUNTS = {
    "11122233334444", "99988877776666", "3020000012345",
    # 실제 사례: 금융감독원 채권소멸 공고의 페퍼저축은행 사기이용계좌 (채권소멸일)
    "32861211967524",  # 2026.10.01
    "32861210909188",  # 2022.11.03
    "32861210854408",  # 2022.07.07
    "32861210712070",  # 2022.01.06
}
FRAUD_PHONES = {
    "01000001111", "07000001234", "01044440000",
    # 실제 사례: 기관 번호 앞에 지역번호를 붙인 사칭 발신번호
    "02112",  # 금융감독원 사칭 (KDI 경제교육·정보센터)
    "0215882100",  # 금융감독원 사칭 (SBS 뉴스)
    "03115882100",  # 금융감독원 사칭 (SBS 뉴스)
    "0215889999",  # 국민은행 사칭 (국민권익위원회)
}
FLAGGED_DOMAINS = {"safe-account-check.example", "police-case-viewer.example"}
REMOTE_CONTROL_APPS = ("팀뷰어", "teamviewer", "애니데스크", "anydesk", "원격지원", "원격제어", "퀵서포트", "quicksupport")
OFFICIAL_NUMBERS = {
    "금융감독원": {"1332"},
    "경찰청": {"112", "182"},
    "검찰청": {"1301"},
}

_IP_HOST = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def _digits(value) -> str:
    return re.sub(r"\D", "", value) if isinstance(value, str) else ""


def check_account(account_number: str) -> dict:
    digits = _digits(account_number)
    if not 8 <= len(digits) <= 16:
        return {"status": "error", "detail": "계좌번호 형식을 알 수 없어 조회하지 못했습니다."}
    if digits in FRAUD_ACCOUNTS:
        return {"status": "flagged", "detail": "사기 신고 이력이 있는 계좌입니다."}
    return {"status": "not_found", "detail": "신고 이력이 조회되지 않았습니다. 안전하다는 뜻은 아닙니다."}


def mock_check_url(url: str) -> dict:
    if not isinstance(url, str) or not url.strip():
        return {"status": "error", "detail": "주소가 비어 있어 조회하지 못했습니다."}
    text = url.strip()
    host = (urlsplit(text if "://" in text else "http://" + text).hostname or "").lower()
    if not host:
        return {"status": "error", "detail": "주소 형식을 알 수 없어 조회하지 못했습니다."}
    if host in FLAGGED_DOMAINS or _IP_HOST.match(host):
        return {"status": "flagged", "detail": "피싱 신고 주소이거나 IP 주소로 바로 접속하게 하는 주소입니다."}
    return {"status": "not_found", "detail": "신고 이력이 조회되지 않았습니다. 안전하다는 뜻은 아닙니다."}


def check_app(app_name: str) -> dict:
    if not isinstance(app_name, str) or not app_name.strip():
        return {"status": "error", "detail": "앱 이름이 비어 있어 조회하지 못했습니다."}
    name = app_name.replace(" ", "").lower()
    if any(app in name for app in REMOTE_CONTROL_APPS):
        return {"status": "flagged", "detail": "원격제어 앱입니다.", "remote_control": True}
    return {"status": "not_found", "detail": "원격제어 앱 목록에 없습니다. 안전하다는 뜻은 아닙니다."}


def check_phone(phone_number: str, claimed_institution: str = "") -> dict:
    digits = _digits(phone_number)
    if len(digits) < 3:
        return {"status": "error", "detail": "전화번호 형식을 알 수 없어 조회하지 못했습니다."}
    if digits in FRAUD_PHONES:
        return {"status": "flagged", "detail": "사기 신고 이력이 있는 전화번호입니다."}
    official = OFFICIAL_NUMBERS.get((claimed_institution or "").strip())
    if official is not None and digits not in official:
        return {"status": "flagged", "detail": f"{claimed_institution} 대표번호({', '.join(sorted(official))})와 다릅니다."}
    if official is not None:
        return {"status": "not_found", "detail": f"사기 신고 이력이 없고 {claimed_institution} 대표번호와 일치합니다. 안전하다는 뜻은 아닙니다."}
    return {"status": "not_found", "detail": "사기 신고 이력이 조회되지 않았습니다. 안전하다는 뜻은 아닙니다."}
