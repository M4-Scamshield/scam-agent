"""모델 도구 스키마와 상태별 허용 목록."""

TOOL_SCHEMAS = {
    "check_account": {
        "name": "check_account",
        "description": "대화에 나온 계좌번호가 사기 신고 계좌인지 조회한다. 계좌번호가 대화에 나왔을 때만 부른다.",
        "input_schema": {
            "type": "object",
            "properties": {"account_number": {"type": "string", "description": "대화에 나온 계좌번호"}},
            "required": ["account_number"],
        },
    },
    "check_url": {
        "name": "check_url",
        "description": "대화에서 접속하라고 한 URL이 Google Safe Browsing 위험 목록에 있는지 조회한다. 미조회는 안전을 뜻하지 않는다.",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "대화에 나온 주소"}},
            "required": ["url"],
        },
    },
    "check_app": {
        "name": "check_app",
        "description": "대화에서 설치하라고 한 앱이 원격제어 앱인지 조회한다.",
        "input_schema": {
            "type": "object",
            "properties": {"app_name": {"type": "string", "description": "대화에 나온 앱 이름"}},
            "required": ["app_name"],
        },
    },
    "check_phone": {
        "name": "check_phone",
        "description": "대화에서 걸라고 한 전화번호가 상대가 내세운 기관의 대표번호와 같은지 조회한다.",
        "input_schema": {
            "type": "object",
            "properties": {
                "phone_number": {"type": "string", "description": "대화에 나온 전화번호"},
                "claimed_institution": {"type": "string", "description": "상대가 내세운 기관 이름(예: 금융감독원)"},
            },
            "required": ["phone_number"],
        },
    },
}

STATE_TOOLS = {"F1": ("check_account",), "F3": ("check_url", "check_app", "check_phone")}
