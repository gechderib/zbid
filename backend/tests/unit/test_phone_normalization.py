from app.domain.phone import normalize_ethiopian_phone


def test_local_leading_zero_becomes_country_code_251():
    assert normalize_ethiopian_phone("0911234567") == "251911234567"


def test_already_prefixed_with_country_code_is_unchanged():
    assert normalize_ethiopian_phone("251911234567") == "251911234567"


def test_plus_prefixed_e164_is_normalized():
    assert normalize_ethiopian_phone("+251911234567") == "251911234567"


def test_spaces_and_dashes_are_stripped():
    assert normalize_ethiopian_phone("09-11 234 567") == "251911234567"
