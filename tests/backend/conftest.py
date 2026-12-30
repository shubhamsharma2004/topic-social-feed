"""Mocked test setup: every external call goes to an in-memory handler, never the network."""

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app

KEY = "test-key"


def story(n, points=1, **extra):
    return {
        "objectID": str(n),
        "title": f"Story {n}",
        "url": f"https://example.com/{n}",
        "author": "ann",
        "created_at_i": 1_700_000_000 + n,
        "points": points,
        "num_comments": 3,
        **extra,
    }


def video(vid, published="2024-01-01T00:00:00Z"):
    return {
        "id": {"videoId": vid},
        "snippet": {
            "title": f"Video &amp; {vid}",
            "channelTitle": "Chan",
            "publishedAt": published,
            "description": "About it",
            "thumbnails": {"medium": {"url": f"https://i.ytimg.com/{vid}.jpg"}},
        },
    }


class FakeUpstream:
    """Answers like Hacker News and YouTube. Override an attribute to change behaviour."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.hacker_news = httpx.Response(200, json={"hits": [story(1), story(2)], "nbPages": 3})
        self.youtube_search = httpx.Response(
            200, json={"items": [video("a"), video("b")], "nextPageToken": "NEXT"}
        )
        self.youtube_videos = httpx.Response(
            200,
            json={
                "items": [
                    {"id": "a", "statistics": {"viewCount": "10", "commentCount": "1"}},
                    {"id": "b", "statistics": {"viewCount": "999"}},
                ]
            },
        )

    def __call__(self, request):
        self.requests.append(request)
        if request.url.host == "hn.test":
            answer = self.hacker_news
        elif request.url.path.endswith("/search"):
            answer = self.youtube_search
        else:
            answer = self.youtube_videos
        if isinstance(answer, type):
            raise answer("boom", request=request)
        return httpx.Response(answer.status_code, content=answer.content)

    def sent_to(self, host):
        return [r for r in self.requests if r.url.host == host]


@pytest.fixture
def upstream():
    return FakeUpstream()


@pytest.fixture
def make_client(upstream):
    def _make(youtube_api_key=KEY, **overrides):
        settings = Settings(
            _env_file=None,
            youtube_api_key=youtube_api_key,
            hacker_news_base_url="https://hn.test",
            youtube_base_url="https://yt.test",
            **overrides,
        )
        app = create_app(settings, transport=httpx.MockTransport(upstream))
        return TestClient(app, raise_server_exceptions=False)

    return _make


@pytest.fixture
def client(make_client):
    return make_client()
