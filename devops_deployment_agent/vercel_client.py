"""Wrapper for interacting with the Vercel REST API.

This module defines a function to create a new deployment via the
Vercel API.  The API requires a bearer token and expects JSON
request bodies.  Endpoints live under ``https://api.vercel.com``
【532354904781907†L76-L113】.

Unlike Render, creating a deployment on Vercel does not require a
pre‑existing service ID.  However, you typically associate a
deployment with a project.  Consult Vercel’s API reference for a full
description of the request payload; this helper covers the minimal
fields necessary to deploy a simple static application.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import requests


class VercelAPIError(Exception):
    """Raised when a Vercel API request fails."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Vercel API error {status_code}: {message}")
        self.status_code = status_code
        self.message = message


def _collect_files(directory: str) -> List[Dict[str, str]]:
    """Recursively walk ``directory`` and return a list of file descriptors.

    Each descriptor is a dict with ``path`` and ``data`` fields.  The
    ``data`` is base64 encoded.  This helper is used to prepare the
    payload for Vercel’s deployments API when deploying arbitrary
    directories.
    """
    files: List[Dict[str, str]] = []
    base_path = Path(directory).resolve()
    for path in base_path.rglob("*"):
        if path.is_file():
            rel_path = str(path.relative_to(base_path))
            with path.open("rb") as f:
                encoded = base64.b64encode(f.read()).decode("utf-8")
            files.append({"path": rel_path, "data": encoded})
    return files


def create_deployment(
    token: str,
    name: str,
    directory: Optional[str] = None,
    project_id: Optional[str] = None,
    team_id: Optional[str] = None,
    target: str = "production",
) -> dict:
    """Create a new deployment on Vercel.

    Args:
        token: Your Vercel access token.  Include this value in the
            ``Authorization`` header as ``Bearer <TOKEN>``【532354904781907†L76-L113】.
        name: The name of the deployment.  Deployments are grouped into
            projects by name.
        directory: Path to a directory whose contents will be uploaded to
            Vercel.  If provided, the directory is zipped up into the
            ``files`` payload.  If omitted, an empty deployment will be
            created which Vercel will attempt to build from your connected
            repository.
        project_id: Optional Vercel project ID.  If you already have a
            project created you can specify its ID to deploy into it.
        team_id: Optional team ID.  If the project belongs to a team,
            append ``teamId=...`` to your API requests【532354904781907†L144-L156】.
        target: Deploy target.  Possible values include ``production``
            and ``preview``.

    Returns:
        A dictionary containing the parsed JSON response from Vercel.

    Raises:
        VercelAPIError: if the API responds with a non‑2xx status code.
        requests.exceptions.RequestException: for network errors.
    """
    url = "https://api.vercel.com/v13/deployments"
    payload: Dict[str, object] = {"name": name, "target": target}
    if directory:
        payload["files"] = _collect_files(directory)
    if project_id:
        payload["projectId"] = project_id
    if team_id:
        url += f"?teamId={team_id}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code // 100 != 2:
        try:
            data = response.json()
            msg = data.get("message") or data.get("error", "Unknown error")
        except Exception:
            msg = response.text
        raise VercelAPIError(response.status_code, msg)
    try:
        return response.json()
    except json.JSONDecodeError:
        return {"raw": response.text}