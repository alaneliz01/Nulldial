from datetime import datetime, time, timedelta, timezone

from app.rules import AliasPolicy, Channel, ContactAction, ContactPolicy, Verdict, evaluate, in_window

NOW = datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc)
NOON = time(12, 0)


def ev(alias, contact=None, channel=Channel.CALL, local=NOON, passed=False):
    return evaluate(alias, contact, channel, now_utc=NOW, local_time=local, has_one_time_pass=passed).verdict


ACTIVE = AliasPolicy(active=True)


def test_unknown_number_requires_handshake():
    assert ev(ACTIVE) is Verdict.HANDSHAKE


def test_missing_burned_and_expired_alias_block():
    assert ev(None) is Verdict.BLOCK
    assert ev(AliasPolicy(active=False)) is Verdict.BLOCK
    assert ev(AliasPolicy(active=True, expires_at=NOW - timedelta(seconds=1))) is Verdict.BLOCK
    assert ev(AliasPolicy(active=True, expires_at=NOW + timedelta(hours=1))) is Verdict.HANDSHAKE


def test_sms_only_alias_rejects_calls():
    sms_only = AliasPolicy(active=True, allow_calls=False)
    assert ev(sms_only, channel=Channel.CALL) is Verdict.BLOCK
    assert ev(sms_only, channel=Channel.SMS) is Verdict.HANDSHAKE


def test_whitelist_and_blacklist():
    assert ev(ACTIVE, ContactPolicy(ContactAction.WHITELIST)) is Verdict.ALLOW
    assert ev(ACTIVE, ContactPolicy(ContactAction.BLACKLIST)) is Verdict.BLOCK


def test_alias_rules_beat_whitelist():
    burned = AliasPolicy(active=False)
    assert ev(burned, ContactPolicy(ContactAction.WHITELIST)) is Verdict.BLOCK


def test_contact_time_window():
    office = ContactPolicy(ContactAction.WHITELIST, window_start=time(9), window_end=time(18))
    assert ev(ACTIVE, office, local=time(10)) is Verdict.ALLOW
    assert ev(ACTIVE, office, local=time(20)) is Verdict.BLOCK


def test_one_time_pass():
    assert ev(ACTIVE, passed=True) is Verdict.ALLOW


def test_overnight_window():
    assert in_window(time(23), time(22), time(6))
    assert in_window(time(5), time(22), time(6))
    assert not in_window(time(12), time(22), time(6))
