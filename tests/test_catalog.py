"""Catalogue contract tests, runnable without a live Home Assistant."""

import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

import pytest

# Load the pure catalogue without importing the HA runtime entry point.
PACKAGE = Path(__file__).parents[1] / "custom_components" / "dragon_ball_radar"
package = ModuleType("radar_model")
package.__path__ = [str(PACKAGE)]
sys.modules["radar_model"] = package
spec = importlib.util.spec_from_file_location("radar_model.catalog", PACKAGE / "catalog.py")
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


def state(name="Name", status="home", **attributes):
    return SimpleNamespace(state=status, attributes={"friendly_name": name, **attributes})


def test_people_with_trackers_included_even_without_location():
    states = {
        "person.a": state("A", device_trackers=["device_tracker.phone"], latitude=1, longitude=2),
        "person.b": state("B", status="unknown", device_trackers=["device_tracker.offline"]),
        "person.c": state("C", device_trackers=[]),
        "device_tracker.phone": state("Phone", latitude=1, longitude=2),
    }
    result = catalog.build_catalog(states, {})
    assert [item["id"] for item in result["targets"]] == ["person.a", "person.b"]
    assert result["targets"][1]["located"] is False
    assert result["owner"] is None


def test_five_slots_are_additional_and_persist_missing_references():
    options = {f"tracker_{i}": f"device_tracker.pet{i}" for i in range(1, 6)}
    options["person"] = "person.owner"
    states = {"person.owner": state(device_trackers=["device_tracker.phone"])}
    result = catalog.build_catalog(states, options)
    assert len(result["targets"]) == 6
    assert result["owner"]["id"] == "person.owner"
    assert result["targets"][-1]["located"] is False
    assert "latitude" not in result["owner"]


@pytest.mark.parametrize("lat,lon", [(True, 1), (91, 1), (0, 181), (float("nan"), 0), (0, float("inf")), (None, 2), ("0", "1")])
def test_invalid_coordinates_never_generate_a_position(lat, lon):
    result = catalog.target("device_tracker.pet", {"device_tracker.pet": state(latitude=lat, longitude=lon)})
    assert result["located"] is False
    assert "latitude" not in result


def test_zero_coordinates_valid_but_freshness_is_not_invented():
    result = catalog.target("person.a", {"person.a": state(latitude=0, longitude=0, gps_accuracy=12)})
    assert result["located"] is True
    assert result["latitude"] == 0
    assert result["accuracy"] == 12
    assert result["position_time"] is None


@pytest.mark.parametrize("status", ["unknown", "unavailable"])
def test_unavailable_state_drops_old_coordinates(status):
    result = catalog.target("person.a", {"person.a": state(status=status, latitude=1, longitude=2)})
    assert result["located"] is False


def test_duplicate_slots_rejected():
    with pytest.raises(ValueError, match="duplicate_tracker"):
        catalog.validate_options({"tracker_1": "device_tracker.pet", "tracker_5": "device_tracker.pet"})
    catalog.validate_options({"tracker_1": "", "tracker_2": ""})


def test_wrong_domains_rejected():
    with pytest.raises(ValueError, match="invalid_tracker"):
        catalog.validate_options({"tracker_1": "sensor.temperature"})
    with pytest.raises(ValueError, match="invalid_person"):
        catalog.validate_options({"person": "device_tracker.phone"})


def test_capacity_is_explicit_and_names_cannot_inject_roller_rows():
    states = {f"person.p{i:02}": state("A\nB", device_trackers=["device_tracker.phone"]) for i in range(40)}
    result = catalog.build_catalog(states, {})
    assert len(result["targets"]) == 32
    assert result["overflow"] == 8
    assert result["targets"][0]["name"] == "A B"


def test_catalogue_is_rebuilt_after_tracker_assigned_or_removed():
    states = {"person.a": state(device_trackers=[])}
    assert catalog.build_catalog(states, {})["targets"] == []
    states["person.a"].attributes["device_trackers"] = ["device_tracker.phone"]
    assert len(catalog.build_catalog(states, {})["targets"]) == 1
    states["person.a"].attributes["device_trackers"] = []
    assert catalog.build_catalog(states, {})["targets"] == []
