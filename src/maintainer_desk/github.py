"""A tiny GitHub REST client built on the standard library only.

The transport is injectable so tests never touch the network. A token is
read from the ``GITHUB_TOKEN`` environment variable when present and is
only ever sent as an Authorization header. It is never stored on disk.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable

API_ROOT = "https://api.github.com"

# transport(url, headers) -> (status_code, parsed_json_or_None)
Transport = Callable[[str, dict[str, str]], "tuple[int, Any]"]


class GitHubError(RuntimeError):
    """Raised when the GitHub API cannot answer a request."""


def urllib_transport(url: str, headers: dict[str, str]) -> tuple[int, Any]:
    """Default transport using urllib. Returns (status, parsed JSON)."""
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body) if body else None
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            payload: Any = json.loads(body) if body else None
        except json.JSONDecodeError:
            payload = None
        return error.code, payload
    except urllib.error.URLError as error:
        raise GitHubError(f"network error talking to GitHub: {error.reason}") from error


class GitHubClient:
    """Read-only access to the public GitHub REST API."""

    def __init__(
        self,
        transport: Transport | None = None,
        token: str | None = None,
        api_root: str = API_ROOT,
    ) -> None:
        self._transport = transport or urllib_transport
        self._token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        self._api_root = api_root.rstrip("/")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "maintainer-desk",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def get(self, path: str) -> Any:
        """GET one API path. Raises GitHubError on a non-200 answer."""
        status, payload = self._transport(self._api_root + path, self._headers())
        if status != 200:
            message = ""
            if isinstance(payload, dict):
                message = str(payload.get("message", ""))
            raise GitHubError(f"GitHub API {status} for {path}: {message}".strip())
        return payload

    def get_optional(self, path: str) -> Any | None:
        """GET one API path, returning None instead of raising on 404."""
        status, payload = self._transport(self._api_root + path, self._headers())
        if status == 404:
            return None
        if status != 200:
            raise GitHubError(f"GitHub API {status} for {path}")
        return payload

    def get_paginated(self, path: str, per_page: int = 100, max_pages: int = 10) -> list[Any]:
        """GET a list endpoint, following pages until a short page arrives."""
        separator = "&" if "?" in path else "?"
        items: list[Any] = []
        for page in range(1, max_pages + 1):
            payload = self.get(f"{path}{separator}per_page={per_page}&page={page}")
            if not isinstance(payload, list):
                raise GitHubError(f"expected a list from {path}")
            items.extend(payload)
            if len(payload) < per_page:
                break
        return items
