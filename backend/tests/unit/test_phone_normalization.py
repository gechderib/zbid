from app.domain.phone import normalize_ethiopian_phone


def test_local_leading_zero_becomes_country_code_251():
    assert normalize_ethiopian_phone("0911234567") == "251911234567"


def test_already_prefixed_with_country_code_is_unchanged():
    assert normalize_ethiopian_phone("251911234567") == "251911234567"


def test_plus_prefixed_e164_is_normalized():
    assert normalize_ethiopian_phone("+251911234567") == "251911234567"


def test_spaces_and_dashes_are_stripped():
    assert normalize_ethiopian_phone("09-11 234 567") == "251911234567"


def test_bare_subscriber_number_with_no_prefix_gets_country_code():
    """Real bug: a bare 9-digit number (no leading 0, no 251) passed through unchanged,
    silently storing it in a format nothing else in the system ever looks up by — e.g.
    app/db/create_superuser.py's interactive prompt collects exactly this format."""
    assert normalize_ethiopian_phone("911234567") == "251911234567"
    assert normalize_ethiopian_phone("711234567") == "251711234567"


def test_bare_number_not_starting_with_7_or_9_is_left_alone():
    assert normalize_ethiopian_phone("123456789") == "123456789"
