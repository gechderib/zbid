from app.domain.phone import to_chapa_phone


def test_local_leading_zero_becomes_country_code_251():
    assert to_chapa_phone("0911234567") == "251911234567"


def test_already_prefixed_with_country_code_is_unchanged():
    assert to_chapa_phone("251911234567") == "251911234567"


def test_plus_prefixed_e164_is_normalized():
    assert to_chapa_phone("+251911234567") == "251911234567"


def test_spaces_and_dashes_are_stripped():
    assert to_chapa_phone("09-11 234 567") == "251911234567"
