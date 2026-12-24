import sys

import pytest

# These modules import Windows system APIs during collection. The fixture containing
# the approved training example remains byte-for-byte identical on both platforms.
collect_ignore = (
    ["test_windows_runner.py", "test_toolchain.py", "test_scale.py"]
    if sys.platform == "linux"
    else []
)


def pytest_collection_modifyitems(items):
    linux = sys.platform == "linux"
    for item in items:
        if not linux and item.get_closest_marker("linux_only"):
            item.add_marker(pytest.mark.skip(reason="requires real Linux cgroup v2"))
        if (
            linux
            and item.name
            == "test_repeated_node_setup_verifies_the_full_tree_without_rotating_a_held_binary"
        ):
            item.add_marker(
                pytest.mark.skip(reason="tests Windows Node ZIP and held executable semantics")
            )
