"""Create Mix must say why a mix design could not be saved."""

import pytest
from pydantic import ValidationError

from app.models.mix_design import MixDesignComponentData, MixDesignCreate
from app.windows.panels.mix_design_panel import MixDesignPanel

VALID = dict(name='mix', water_binder_ratio=0.4, total_water_content=0.4, air_content=0.0,
             water_volume_fraction=0.5, air_volume_fraction=0.0)


def describe(model, **fields):
    with pytest.raises(ValidationError) as caught:
        model(**fields)
    return MixDesignPanel._describe_validation_error(caught.value).splitlines()


@pytest.mark.parametrize('change, expected', [
    ({'name': 'my/mix'}, 'Mix name: Cannot contain "/"'),
    ({'name': 'n' * 200}, 'Mix name: Too long; use 100 characters or fewer'),
    ({'system_size_x': 10},
     'System size x: Input should be greater than or equal to 25 (entered: 10)'),
])
def test_bad_field_is_named(change, expected):
    assert describe(MixDesignCreate, **{**VALID, **change}) == [expected]


def test_every_bad_field_gets_a_line():
    assert len(describe(MixDesignCreate, **{**VALID, 'name': 'a:b', 'resolution': 0.0})) == 2


def test_component_field():
    lines = describe(MixDesignComponentData, material_id=1, material_name='Portlandite',
                     mass_fraction=0.5, volume_fraction=0.2, specific_gravity=12.5)
    assert lines == ['Specific gravity: Input should be less than or equal to 10 (entered: 12.5)']
