from datetime import UTC, datetime, timedelta

import pytest

from modules.auth.domain.entities import Credential, Identity, Session, User
from modules.auth.domain.exceptions import (
    InvalidCredentialError,
    InvalidIdentifierError,
    InvalidIdentityTypeError,
    SessionExpiredError,
)
from modules.auth.domain.value_objects import (
    CredentialType,
    IdentityType,
    UserStatus,
    detect_identity_type,
    normalize_identifier,
    parse_identity_type,
)


def test_user_create_returns_active_user_with_private_state() -> None:
    user = User.create()

    assert user.id is not None
    assert user.status is UserStatus.ACTIVE
    assert user.is_active is True
    assert user.created_at.tzinfo is not None
    user.ensure_can_authenticate()


def test_identity_create_normalizes_identifiers() -> None:
    user_id = User.create().id

    email = Identity.create(
        user_id=user_id, identity_type=IdentityType.EMAIL, identifier=" Student@Example.COM "
    )
    phone = Identity.create(
        user_id=user_id, identity_type=IdentityType.PHONE, identifier="8 (999) 123-45-67"
    )
    username = Identity.create(
        user_id=user_id, identity_type=IdentityType.USERNAME, identifier="Student_2026"
    )

    assert email.identifier == "student@example.com"
    assert phone.identifier == "+79991234567"
    assert username.identifier == "student_2026"
    assert {email.identity_type, phone.identity_type, username.identity_type} == {
        IdentityType.EMAIL,
        IdentityType.PHONE,
        IdentityType.USERNAME,
    }


@pytest.mark.parametrize(
    ("identity_type", "raw"),
    [
        (IdentityType.EMAIL, "not-an-email"),
        (IdentityType.EMAIL, "student@localhost"),
        (IdentityType.PHONE, "+7 (999) abc"),
        (IdentityType.PHONE, "12345"),
        (IdentityType.USERNAME, "ab"),
        (IdentityType.USERNAME, "1student"),
        (IdentityType.USERNAME, "student-name"),
        (IdentityType.USERNAME, "student@example.com"),
    ],
)
def test_identity_create_rejects_invalid_identifiers(identity_type: IdentityType, raw: str) -> None:
    with pytest.raises(InvalidIdentifierError):
        Identity.create(user_id=User.create().id, identity_type=identity_type, identifier=raw)


def test_detect_and_parse_identity_types() -> None:
    assert detect_identity_type("Student@Example.com") is IdentityType.EMAIL
    assert detect_identity_type("8 999 123-45-67") is IdentityType.PHONE
    assert detect_identity_type("+7 (999) 123-45-67") is IdentityType.PHONE
    assert detect_identity_type("Student_2026") is IdentityType.USERNAME
    assert parse_identity_type(" EMAIL ") is IdentityType.EMAIL

    with pytest.raises(InvalidIdentityTypeError):
        parse_identity_type("telegram")


def test_phone_normalization_variants() -> None:
    assert normalize_identifier(IdentityType.PHONE, "+7 999 123 45 67") == "+79991234567"
    assert normalize_identifier(IdentityType.PHONE, "9991234567") == "+79991234567"
    assert normalize_identifier(IdentityType.PHONE, "89991234567") == "+79991234567"


def test_credential_create_requires_secret() -> None:
    user_id = User.create().id
    credential = Credential.create(
        user_id=user_id, credential_type=CredentialType.PASSWORD, secret="argon2-hash"
    )
    assert credential.secret == "argon2-hash"

    with pytest.raises(InvalidCredentialError):
        Credential.create(user_id=user_id, credential_type=CredentialType.PASSWORD, secret="")


def test_session_validation_by_expiration() -> None:
    now = datetime.now(UTC)
    session = Session.create(
        user_id=User.create().id,
        token_hash="a" * 64,
        expires_at=now + timedelta(hours=1),
    )
    session.ensure_valid(now)
    assert session.is_expired(now + timedelta(hours=2)) is True

    expired = Session.create(
        user_id=User.create().id,
        token_hash="b" * 64,
        expires_at=now - timedelta(seconds=1),
    )
    assert expired.is_expired(now) is True
    with pytest.raises(SessionExpiredError):
        expired.ensure_valid(now)
