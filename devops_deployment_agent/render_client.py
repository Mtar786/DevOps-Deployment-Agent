"""Wrapper for interacting with the Render REST API.

This module provides a convenience function to trigger a deploy for an
existing Render service.  It requires the service ID and an API key.

The Render API uses bearer token authentication: each request must
include an ``Authorization: Bearer <API_KEY>`` header.  According to
Render’s setup guide, you should create an API key from the Render
Dashboard and never expose it publicly【296742418727465†L206-L241】.
"""

from __future__ import annotations

import json
from typing import Optional

import requests


class RenderAPIError(Exception):
    """Raised when a Render API request fails."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Render API error {status_code}: {message}")
        self.status_code = status_code
        self.message = message


def trigger_deploy(
    service_id: str,
    api_key: str,
    clear_cache: str = "do_not_clear",
    commit_id: Optional[str] = None,
    message: Optional[str] = None,
) -> dict:
    """Trigger a deployment for an existing Render service.

    Args:
        service_id: The unique ID of the Render service.  You can find
            this value in the URL of your service in the Render dashboard.
        api_key: Your Render API key.  Pass this in the
            ``Authorization`` header as a bearer token【296742418727465†L206-L241】.
        clear_cache: Whether to clear the build cache prior to the deploy.
            Valid values are ``"clear"`` and ``"do_not_clear"``.  The
            default is ``"do_not_clear"``.
        commit_id: Optional SHA of the Git commit to deploy.  If omitted
            Render will deploy the latest commit on the service’s connected
            branch.
        message: An optional message to attach to the deploy.

    Returns:
        The parsed JSON response from Render as a Python dictionary.

    Raises:
        RenderAPIError: if the request returns a non‑2xx status code.
        requests.exceptions.RequestException: for network‑related errors.
    """
    url = f"https://api.render.com/v1/services/{service_id}/deploys"
    payload: dict[str, str] = {"clearCache": clear_cache}
    if commit_id:
        payload["commitId"] = commit_id
    if message:
        payload["message"] = message
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code // 100 != 2:
        # Attempt to extract error message from JSON response
        try:
            data = response.json()
            msg = data.get("message") or data.get("error", "Unknown error")
        except Exception:
            msg = response.text
        raise RenderAPIError(response.status_code, msg)
    try:
        return response.json()
    except json.JSONDecodeError:
        return {"raw": response.text}