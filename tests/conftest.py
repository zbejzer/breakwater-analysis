"""Shared pytest configuration for the breakwater analysis test suite."""
import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--generate-previews",
        action="store_true",
        default=False,
        help=(
            "write synthetic preview.png/preview.gif artifacts under "
            "build/tests/synthetic/<case-id>/"
        ),
    )


@pytest.fixture
def generate_previews(request):
    return bool(request.config.getoption("--generate-previews"))
