"""The mix name is cleaned the same way for the page, the folder and the saved design."""

import pytest

from app.windows.panels.mix_design_panel import MixDesignPanel


@pytest.mark.parametrize('typed, used', [
    ('cem151-w32', 'cem151-w32'),
    (' my/mix 1 ', 'mymix1'),
    ('a:b*c?', 'abc'),
    ('///', ''),
    ('', ''),
])
def test_safe_mix_name(typed, used):
    assert MixDesignPanel._safe_mix_name(typed) == used
