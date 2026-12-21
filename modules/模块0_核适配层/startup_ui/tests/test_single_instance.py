import os

import pytest

from startup_ui import single_instance


@pytest.mark.skipif(os.name != "nt", reason="Windows named mutex only")
def test_single_instance_per_tag():
    tag = "f43-u1-unit-test"
    assert single_instance.acquire(tag) is True
    # a second acquire for the same tag must be refused (no window stacking)
    assert single_instance.acquire(tag) is False
    single_instance.release()
    assert single_instance.acquire(tag) is True
    single_instance.release()


def test_different_tags_are_independent():
    if os.name == "nt":
        assert single_instance.acquire("f43-u1-tag-a") is True
        assert single_instance.acquire("f43-u1-tag-b") is True
        single_instance.release()
        single_instance.release()
    else:
        assert single_instance.acquire("f43-u1-tag-a") is True
