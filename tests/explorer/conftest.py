import pytest


# pytest-playwright 0.10.0 defines this fixture as an instance method, deprecated in pytest 9.2.
# Remove this override once the locked plugin includes microsoft/playwright-pytest#345.
@pytest.fixture(scope="session")
def base_url(pytestconfig: pytest.Config) -> str | None:
    return pytestconfig.getoption("--base-url") or pytestconfig.getini("base_url") or None
