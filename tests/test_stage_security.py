import time
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from sanity_app.security import new_totp_secret, totp_code, verify_totp, password_hash, verify_password, ROLE_BY_STAGE, require_stage_admin


def test_totp_rotating_code_verifies():
    secret = new_totp_secret()
    now = int(time.time())
    code = totp_code(secret, now)
    assert verify_totp(secret, code)
    assert len(code) == 6


def test_password_hash_and_verify():
    encoded = password_hash('A-Long-Unique-Password!2026')
    assert verify_password('A-Long-Unique-Password!2026', encoded)
    assert not verify_password('wrong-password', encoded)


def test_each_stage_has_distinct_admin_role():
    assert len(set(ROLE_BY_STAGE.values())) == 7
    assert ROLE_BY_STAGE['RULE_ENGINE'] == 'RULE_ENGINE_ADMIN'


def test_stage_admin_cannot_access_another_stage():
    user = SimpleNamespace(role='RULE_ENGINE_ADMIN')
    require_stage_admin('RULE_ENGINE', user)
    with pytest.raises(HTTPException) as exc:
        require_stage_admin('MANAGEMENT_SYSTEM', user)
    assert exc.value.status_code == 403

def test_super_admin_can_access_all_stages():
    user = SimpleNamespace(role='SUPER_ADMIN')
    for stage in ROLE_BY_STAGE:
        require_stage_admin(stage, user)
