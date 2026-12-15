import pytest

from scamshield.agents.url_agent import extract_numbers
from scamshield.tools.mock import check_account, check_phone

REAL_CASE_ACCOUNTS = ["328-61-21-1967524", "328-61-21-0909188", "328-61-21-0854408", "328-61-21-0712070"]
REAL_CASE_PHONES = ["02-112", "02-1588-2100", "031-1588-2100", "02-1588-9999", "010-4444-0000"]


@pytest.mark.parametrize("account", REAL_CASE_ACCOUNTS)
def test_real_case_accounts_are_flagged(account):
    assert check_account(account)["status"] == "flagged"
    assert extract_numbers(f"이 계좌 {account}로 보내래요") == [{"type": "account", "value": account.replace("-", "")}]


@pytest.mark.parametrize("phone", REAL_CASE_PHONES)
def test_real_case_phones_are_flagged(phone):
    assert check_phone(phone)["status"] == "flagged"


@pytest.mark.parametrize("phone", REAL_CASE_PHONES[1:])
def test_real_case_phones_are_extracted_from_chat(phone):
    assert extract_numbers(f"{phone}로 전화하래요") == [{"type": "phone", "value": phone.replace("-", "")}]
