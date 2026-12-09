"""The package is installed (pip install -e .), so it is imported as
ovos_skill_cooking_teacher."""
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# keep the tests' learners and settings out of the user's folders
_TMP = tempfile.mkdtemp(prefix="cooking-teacher-tests-")
atexit.register(shutil.rmtree, _TMP, ignore_errors=True)
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def no_national_tables(request, monkeypatch):
    """The tests know USDA's numbers; installed national food tables
    (ovos-teacher-data-food-*) would change them. A test that wants tables
    puts them in ``food_tables`` ({"food-se": {...food.json...}}); a test
    marked ``real_tables`` uses the installed ones."""
    if request.node.get_closest_marker("real_tables"):
        yield {}
        return
    from ovos_skill_cooking_teacher import food
    tables = {}
    monkeypatch.setattr(food, "package", lambda name: tables.get(name))
    yield tables


@pytest.fixture
def food_tables(no_national_tables):
    return no_national_tables


def pytest_configure(config):
    config.addinivalue_line("markers", "real_tables: use the installed national food tables")
