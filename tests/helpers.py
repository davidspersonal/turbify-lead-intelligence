"""Shared fakes so tests never touch the network."""

import requests


class FakeResponse:

    def __init__(self, status_code=200, text="", content_type="text/html",
                 url=""):
        self.status_code = status_code
        self.text = text
        self.headers = {"Content-Type": content_type}
        self.url = url

    @property
    def ok(self):
        return self.status_code < 400


class FakeSession:
    """Maps URL -> FakeResponse (or an exception to raise).
    Unmapped URLs answer 404."""

    def __init__(self, pages=None):
        self.pages = dict(pages or {})
        self.calls = []
        self.headers = {}

    def get(self, url, **kwargs):
        self.calls.append(url)
        item = self.pages.get(url)

        if item is None:
            return FakeResponse(404, "Not found", url=url)

        if isinstance(item, Exception):
            raise item

        if not item.url:
            item.url = url

        return item


def html(body="", head=""):
    return f"<html><head>{head}</head><body>{body}</body></html>"


CONNECTION_ERROR = requests.ConnectionError("connection refused")
