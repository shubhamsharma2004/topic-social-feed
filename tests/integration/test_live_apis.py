"""Real calls to Hacker News and YouTube. Not part of the default test run.

Run: pytest tests/integration
"""

import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app

pytestmark = pytest.mark.integration
URL = "/api/v1/feed/search"


def test_hacker_news_search_and_paging():
    params = {"q": "python", "source": "hacker_news", "limit": 5}
    # The context manager keeps one event loop, as in production, so connections are reused.
    with TestClient(create_app(Settings())) as client:
        first = client.get(URL, params=params)
        assert first.status_code == 200, first.text
        second = client.get(URL, params={**params, "cursor": first.json()["next_cursor"]})
    assert second.status_code == 200, second.text
    pages = [{item["id"] for item in r.json()["items"]} for r in (first, second)]
    assert len(pages[0]) == 5
    assert pages[0].isdisjoint(pages[1])


def test_youtube_search():
    settings = Settings()
    if not settings.youtube_api_key.get_secret_value():
        pytest.skip("YOUTUBE_API_KEY is not set")
    with TestClient(create_app(settings)) as client:
        response = client.get(URL, params={"q": "python", "source": "youtube"})
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert items
    assert any(item["popularity"] > 0 for item in items)
