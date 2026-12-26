#!/usr/bin/env python3
"""
Tests for the check for a newer release on GitHub. No network access.

Run with: python -m pytest tests/test_update_check.py -v
"""

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from app.resources.app_info import APP_VERSION
from app.utils import update_check
from app.utils.update_check import UpdateCheckError, check_for_update, version_key


def release(tag, draft=False):
    return {'tag_name': tag, 'draft': draft, 'prerelease': True, 'html_url': f"https://x/{tag}"}


class TestUpdateCheck(unittest.TestCase):
    def answer(self, result):
        kwargs = {'side_effect': result} if isinstance(result, Exception) else \
                 {'return_value': io.BytesIO(result)}
        return mock.patch.object(update_check.urllib.request, 'urlopen', **kwargs)

    def test_version_order(self):
        ordered = ['1.0.0-alpha.3', '1.0.0-alpha.3.1', '1.0.0-alpha.4', 'v1.0.0-alpha.4.7',
                   '1.0.0-alpha.4.10', '1.0.0-alpha.5', '1.0.0-beta.1', '1.0.0-rc.1',
                   '1.0.0', '1.0.1-alpha.1', '1.10.0']
        keys = [version_key(v) for v in ordered]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(set(keys)), len(keys))
        self.assertIsNone(version_key('nightly'))

    def test_app_version_is_understood(self):
        self.assertIsNotNone(version_key(APP_VERSION))

    def test_result(self):
        # Not in version order, as when an older line gets a late patch
        data = json.dumps([release('v1.0.0-alpha.4.9'), release('v1.0.0-alpha.4.10'),
                           release('v1.0.0-alpha.6', draft=True), release('nightly')]).encode()
        with self.answer(data):
            self.assertEqual(check_for_update('1.0.0-alpha.4.7'),
                             ('1.0.0-alpha.4.10', 'https://x/v1.0.0-alpha.4.10'))
        for current in ('1.0.0-alpha.4.10', '1.0.0-alpha.5'):
            with self.answer(data):
                self.assertIsNone(check_for_update(current))

    def test_failures_give_a_plain_message(self):
        for result, expected in (
                (urllib.error.URLError('offline'), "internet connection"),
                (TimeoutError(), "internet connection"),
                (urllib.error.HTTPError('u', 403, 'limit', {}, None), "in an hour"),
                (urllib.error.HTTPError('u', 500, 'oops', {}, None), "HTTP 500"),
                (b'<html>', "unexpected"), (b'{"a": 1}', "unexpected"), (b'[]', "No THAMES")):
            with self.subTest(result=result), self.answer(result):
                with self.assertRaisesRegex(UpdateCheckError, expected):
                    check_for_update()


if __name__ == '__main__':
    unittest.main()
