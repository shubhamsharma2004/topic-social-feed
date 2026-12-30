import base64
import time

import httpx
import pytest

from tests.backend.conftest import KEY, story, video

URL = "/api/v1/feed/search"
Q = {"q": "python"}


def ids(response):
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["items"]]


def states(response):
    return {s["id"]: s["state"] for s in response.json()["sources"]}


def test_relevance_alternates_between_sources(client):
    assert ids(client.get(URL, params=Q)) == ["hn:1", "yt:a", "hn:2", "yt:b"]


def test_recent_orders_by_date_across_sources(client, upstream):
    upstream.youtube_search = httpx.Response(
        200, json={"items": [video("old", "2001-01-01T00:00:00Z"), video("new")]}
    )
    response = client.get(URL, params={**Q, "sort": "recent"})
    assert ids(response) == ["yt:new", "hn:2", "hn:1", "yt:old"]
    assert upstream.sent_to("hn.test")[0].url.path == "/search_by_date"


def test_popular_ranks_inside_each_source(client, upstream):
    upstream.hacker_news = httpx.Response(200, json={"hits": [story(1, 5), story(2, 50)]})
    response = client.get(URL, params={**Q, "sort": "popular"})
    assert ids(response) == ["hn:2", "yt:b", "hn:1", "yt:a"]


def test_items_are_normalized(client):
    items = {i["id"]: i for i in client.get(URL, params=Q).json()["items"]}
    assert items["yt:a"]["title"] == "Video & a"
    assert items["yt:a"]["popularity"] == 10
    assert items["yt:b"]["comments"] is None
    assert items["hn:1"]["discussion_url"] == "https://news.ycombinator.com/item?id=1"


def test_external_text_and_links_are_made_safe(client, upstream):
    upstream.hacker_news = httpx.Response(
        200,
        json={
            "hits": [
                story(1, url="javascript:alert(1)", story_text="Hi<p><b>there</b> &lt;3"),
                {"objectID": "2"},  # malformed: skipped
            ]
        },
    )
    items = client.get(URL, params={**Q, "source": "hacker_news"}).json()["items"]
    assert len(items) == 1
    assert items[0]["url"] == "https://news.ycombinator.com/item?id=1"
    assert items[0]["summary"] == "Hi\nthere <3"


def test_source_filter_calls_only_that_source(client, upstream):
    assert ids(client.get(URL, params={**Q, "source": "hacker_news"})) == ["hn:1", "hn:2"]
    assert upstream.sent_to("yt.test") == []


def test_paging_continues_each_source(client, upstream):
    cursor = client.get(URL, params=Q).json()["next_cursor"]
    upstream.requests.clear()
    client.get(URL, params={**Q, "cursor": cursor})
    assert upstream.sent_to("hn.test")[0].url.params["page"] == "1"
    assert upstream.sent_to("yt.test")[0].url.params["pageToken"] == "NEXT"


def test_finished_source_is_not_called_again(client, upstream):
    upstream.hacker_news = httpx.Response(200, json={"hits": [story(1)], "nbPages": 1})
    cursor = client.get(URL, params=Q).json()["next_cursor"]
    upstream.requests.clear()
    client.get(URL, params={**Q, "cursor": cursor})
    assert upstream.sent_to("hn.test") == []


@pytest.mark.parametrize(
    "raw", [b"not json", b"[]", b'{"nope":"1"}', b'{"hacker_news":1}', b'{"hacker_news":"-1"}']
)
def test_tampered_cursor_is_rejected(client, upstream, raw):
    cursor = base64.urlsafe_b64encode(raw).decode()
    response = client.get(URL, params={**Q, "cursor": cursor})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_cursor"
    assert upstream.requests == []


def test_one_failing_source_does_not_break_the_feed(client, upstream):
    upstream.youtube_search = httpx.ReadTimeout
    response = client.get(URL, params=Q)
    assert ids(response) == ["hn:1", "hn:2"]
    assert states(response) == {"hacker_news": "ok", "youtube": "failed"}
    assert response.headers["cache-control"] == "no-store"


def test_feed_fails_when_every_source_fails(client, upstream):
    upstream.hacker_news = httpx.ReadTimeout
    upstream.youtube_search = httpx.Response(500)
    response = client.get(URL, params=Q)
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "upstream_timeout"


@pytest.mark.parametrize(
    ("reason", "status", "code"),
    [
        ("quotaExceeded", 503, "upstream_rate_limited"),
        ("accessNotConfigured", 502, "upstream_unavailable"),
    ],
)
def test_youtube_quota_is_told_apart_from_other_refusals(client, upstream, reason, status, code):
    upstream.youtube_search = httpx.Response(403, json={"error": {"errors": [{"reason": reason}]}})
    response = client.get(URL, params={**Q, "source": "youtube"})
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_videos_survive_missing_statistics(client, upstream):
    upstream.youtube_videos = httpx.Response(500)
    assert ids(client.get(URL, params={**Q, "source": "youtube"})) == ["yt:a", "yt:b"]


def test_works_without_a_youtube_key(make_client, upstream):
    response = make_client(youtube_api_key="").get(URL, params=Q)
    assert ids(response) == ["hn:1", "hn:2"]
    assert states(response)["youtube"] == "not_configured"
    assert upstream.sent_to("yt.test") == []


def test_key_is_sent_as_a_header_and_never_returned(client, upstream, caplog):
    upstream.youtube_videos = httpx.Response(500)
    response = client.get(URL, params=Q)
    for request in upstream.sent_to("yt.test"):
        assert request.headers["x-goog-api-key"] == KEY
        assert KEY not in str(request.url)
    assert KEY not in response.text
    assert KEY not in client.get("/api/v1/feed/sources").text
    assert KEY not in caplog.text


def test_rejection_reason_is_logged_without_free_text(client, upstream, caplog):
    upstream.youtube_search = httpx.Response(
        400,
        json={"error": {"message": f"bad {KEY}", "errors": [{"reason": "API_KEY_INVALID"}]}},
    )
    client.get(URL, params={**Q, "source": "youtube"})
    assert "HTTP 400 (API_KEY_INVALID)" in caplog.text
    assert KEY not in caplog.text


@pytest.mark.parametrize(
    ("text", "tags"),
    [
        ("latest AI updates", ["AI"]),
        ("#AI, #robotics", ["AI", "robotics"]),
        ("AI, ai , climate tech", ["AI", "climate tech"]),
        ("new", ["new"]),
    ],
)
def test_topic_is_cleaned_into_tags(client, text, tags):
    assert client.get(URL, params={"q": text}).json()["tags"] == tags


def test_several_tags_match_any_and_do_not_repeat(client, upstream):
    response = client.get(URL, params={"q": "AI, climate tech"})
    assert ids(response) == ["hn:1", "yt:a", "hn:2", "yt:b"]
    assert [r.url.params["query"] for r in upstream.sent_to("hn.test")] == ["AI", "climate tech"]
    youtube = [r for r in upstream.sent_to("yt.test") if r.url.path == "/search"]
    assert [r.url.params["q"] for r in youtube] == ['AI|"climate tech"']


def test_only_recent_items_are_requested_by_default(client, upstream):
    client.get(URL, params=Q)
    since = int(upstream.sent_to("hn.test")[0].url.params["numericFilters"].split(">")[1])
    assert 30 <= (time.time() - since) / 86400 <= 31
    assert upstream.sent_to("yt.test")[0].url.params["publishedAfter"].endswith("T00:00:00Z")


def test_any_period_has_no_date_limit(client, upstream):
    client.get(URL, params={**Q, "period": "any"})
    assert "numericFilters" not in upstream.sent_to("hn.test")[0].url.params
    assert "publishedAfter" not in upstream.sent_to("yt.test")[0].url.params


def test_repeated_search_is_cached(client, upstream):
    client.get(URL, params=Q)
    count = len(upstream.requests)
    client.get(URL, params={"q": " PYTHON "})
    assert len(upstream.requests) == count


@pytest.mark.parametrize(
    "bad",
    [
        {"q": ""},
        {"q": "a"},
        {"q": "x" * 101},
        {"source": "x"},
        {"sort": "x"},
        {"period": "x"},
        {"q": ", #"},
        {"q": "a1,b2,c3,d4,e5,f6"},
        {"limit": 26},
    ],
)
def test_rejects_invalid_input(client, upstream, bad):
    response = client.get(URL, params={**Q, **bad})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert upstream.requests == []


def test_lists_sources(make_client):
    body = make_client(youtube_api_key="").get("/api/v1/feed/sources").json()
    assert body["sources"] == [
        {"id": "hacker_news", "label": "Hacker News", "is_configured": True},
        {"id": "youtube", "label": "YouTube", "is_configured": False},
    ]
