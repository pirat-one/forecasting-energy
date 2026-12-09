"""Smoke tests: the package layout imports and the core libraries are installed."""

import importlib

import pytest


@pytest.mark.parametrize(
    "module",
    ["src", "src.data", "src.features", "src.models", "src.evaluation"],
)
def test_project_packages_import(module: str) -> None:
    importlib.import_module(module)


@pytest.mark.parametrize(
    "library",
    ["pandas", "pyarrow", "sklearn", "skforecast", "statsmodels", "lightgbm", "holidays"],
)
def test_core_libraries_import(library: str) -> None:
    importlib.import_module(library)
