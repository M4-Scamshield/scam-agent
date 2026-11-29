"""허용된 도구 이름을 실제 함수로 연결한다."""

from scamshield.tools.mock import check_account, check_app, check_phone
from scamshield.tools.url import check_url


TOOL_FUNCTIONS = {
    "check_account": check_account,
    "check_url": check_url,
    "check_app": check_app,
    "check_phone": check_phone,
}

def run_tool(name: str, arguments) -> dict:
    func = TOOL_FUNCTIONS.get(name)
    if func is None or not isinstance(arguments, dict):
        return {"status": "error", "detail": "알 수 없는 조회 요청입니다."}
    try:
        return func(**arguments)
    except Exception:  # Haiku가 낸 잘못된 입력이 같은 응답의 다른 tool 결과까지 버리게 하지 않는다.
        return {"status": "error", "detail": "조회 입력이 잘못되었습니다."}
