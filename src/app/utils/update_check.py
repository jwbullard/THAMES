#!/usr/bin/env python3
"""
Check the THAMES GitHub page for a newer release.

No GTK here: check_for_update() waits for the network, so call it from a
background thread. The request carries no information about the user.
"""

import json
import re
import ssl
import urllib.error
import urllib.request
from typing import NamedTuple, Optional

from app.resources.app_info import APP_VERSION, APP_WEBSITE

# The full list, because /releases/latest leaves out prereleases
RELEASES_API_URL = APP_WEBSITE.replace(
    "https://github.com/", "https://api.github.com/repos/") + "/releases?per_page=100"
TIMEOUT_SECONDS = 10

_VERSION = re.compile(r"v?(\d+)\.(\d+)\.(\d+)(?:-(alpha|beta|rc)((?:\.\d+)*))?")
_STAGES = {'alpha': 0, 'beta': 1, 'rc': 2, None: 3}


class UpdateCheckError(Exception):
    """The check failed; the message is meant for the user."""


class Release(NamedTuple):
    version: str
    url: str


def version_key(version: str) -> Optional[tuple]:
    """Sort key for versions like '1.0.0-alpha.4.7' or 'v1.0.0'; None if not one."""
    match = _VERSION.fullmatch(version)
    if not match:
        return None
    major, minor, patch, stage, numbers = match.groups()
    return (int(major), int(minor), int(patch), _STAGES[stage],
            tuple(int(n) for n in (numbers or "").split(".") if n))


def newest_release(releases: list) -> Optional[Release]:
    """The release with the highest version in a GitHub API release list."""
    candidates = [r for r in releases if not r['draft'] and version_key(r['tag_name'])]
    if not candidates:
        return None
    newest = max(candidates, key=lambda r: version_key(r['tag_name']))
    return Release(newest['tag_name'].removeprefix('v'), newest['html_url'])


def _ssl_context() -> ssl.SSLContext:
    """System certificates plus certifi's (a packaged Mac app finds no system ones)."""
    context = ssl.create_default_context()
    try:
        import certifi
        context.load_verify_locations(certifi.where())
    except (ImportError, OSError):
        pass  # Windows: the system certificate store is enough
    return context


def check_for_update(current: str = APP_VERSION) -> Optional[Release]:
    """
    Return the newest release if it is newer than the current version, else None.

    Raises:
        UpdateCheckError: If GitHub can't be reached or gives no usable answer
    """
    request = urllib.request.Request(RELEASES_API_URL, headers={
        'User-Agent': 'THAMES', 'Accept': 'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS,
                                    context=_ssl_context()) as response:
            newest = newest_release(json.load(response))
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise UpdateCheckError("GitHub is limiting requests from this network. "
                                   "Try again in an hour.") from e
        raise UpdateCheckError(f"GitHub returned an error (HTTP {e.code}).") from e
    except OSError as e:  # Includes URLError and timeouts
        raise UpdateCheckError("GitHub could not be reached. "
                               "Check your internet connection.") from e
    except (ValueError, KeyError, TypeError) as e:
        raise UpdateCheckError("GitHub returned an unexpected answer.") from e

    if newest is None:
        raise UpdateCheckError("No THAMES releases were found on GitHub.")
    return newest if version_key(newest.version) > version_key(current) else None
