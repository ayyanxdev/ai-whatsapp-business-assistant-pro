from dashboard.auth import authenticate_user, hash_password, verify_password


def test_password_hashing_and_verification() -> None:
    password = "supersecret"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrongpassword", hashed)


def test_admin_authentication_works_with_default_credentials() -> None:
    user = authenticate_user("admin", "admin123")
    assert user is not None
    assert user["role"] == "admin"


def test_staff_authentication_works_with_default_credentials() -> None:
    user = authenticate_user("staff", "staff123")
    assert user is not None
    assert user["role"] == "staff"
