"""Tests for sx127x schema, payload_length, and lna_boost validation."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from esphome.components.sx127x import (
    FSK_SCHEMA,
    LORA_SCHEMA,
    OOK_SCHEMA,
    _validate_common,
    _validate_fsk_ook,
    _validate_lora,
)
import esphome.config_validation as cv
from esphome.core import CORE, Lambda

LENGTH_LAMBDA = Lambda("return x.size() < 3 ? 0 : x[2] + 12;")


def _fsk_config(**overrides: Any) -> dict[str, Any]:
    config = {
        "modulation": "FSK",
        "frequency": 868950000,
        "bandwidth": "125_0kHz",
        "bitsync": True,
        "packet_mode": True,
        "dio0_pin": 26,
        "payload_length": 0,
        "crc_enable": False,
        "lna_boost": False,
        "pa_pin": "BOOST",
        "pa_power": 17,
        "preamble_size": 8,
    }
    config.update(overrides)
    # None leaves the option out
    return {k: v for k, v in config.items() if v is not None}


@pytest.mark.parametrize(
    "overrides",
    [
        {"payload_length": 64, "crc_enable": True},
        {"payload_length": 1024, "dio1_pin": 27},
        {"payload_length": LENGTH_LAMBDA, "dio1_pin": 27},
        # Long packets do not use DIO0
        {"payload_length": LENGTH_LAMBDA, "dio1_pin": 27, "dio0_pin": None},
    ],
)
def test_payload_length_valid(overrides: dict[str, Any]) -> None:
    """Short, long and lambda lengths are accepted where supported."""
    config = _fsk_config(**overrides)
    assert _validate_fsk_ook(config) is config


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (
            {"packet_mode": False, "payload_length": 65},
            "packet_mode is required when payload_length > 64 or is a lambda",
        ),
        (
            {"packet_mode": False, "payload_length": LENGTH_LAMBDA, "dio1_pin": 27},
            "packet_mode is required when payload_length > 64 or is a lambda",
        ),
        # Short packets in packet mode need DIO0 for PayloadReady
        ({"payload_length": 8, "dio0_pin": None}, "dio0_pin"),
        (
            {"payload_length": 65},
            "dio1_pin is required",
        ),
        (
            {"payload_length": LENGTH_LAMBDA},
            "dio1_pin is required",
        ),
        (
            {"payload_length": 65, "dio1_pin": 27, "crc_enable": True},
            "crc_enable is not available",
        ),
        (
            {"payload_length": 64, "dio1_pin": 27},
            "dio1_pin is only used",
        ),
        (
            {"packet_mode": False, "dio1_pin": 27},
            "dio1_pin is only used",
        ),
    ],
)
def test_payload_length_invalid(overrides: dict[str, Any], message: str) -> None:
    """Invalid payload_length combinations are rejected with a clear message."""
    with pytest.raises(cv.Invalid, match=message):
        _validate_fsk_ook(_fsk_config(**overrides))


def test_lora_and_modulation_specific_keys() -> None:
    assert "spreading_factor" in LORA_SCHEMA.schema
    assert "coding_rate" in LORA_SCHEMA.schema
    assert "dio1_pin" not in LORA_SCHEMA.schema
    assert "bitsync" not in LORA_SCHEMA.schema
    assert "afc_bandwidth" not in LORA_SCHEMA.schema

    assert "afc_bandwidth" in FSK_SCHEMA.schema
    assert "deviation" in FSK_SCHEMA.schema
    assert "afc_bandwidth" not in OOK_SCHEMA.schema
    assert "deviation" not in OOK_SCHEMA.schema
    assert "spreading_factor" not in FSK_SCHEMA.schema

    with pytest.raises(cv.Invalid, match="Payload length must be set"):
        _validate_lora({"spreading_factor": 6, "payload_length": 0})
    assert _validate_lora({"spreading_factor": 7, "payload_length": 0}) == {
        "spreading_factor": 7,
        "payload_length": 0,
    }


def test_lna_boost_validation() -> None:
    config_hf = _fsk_config(frequency=868950000, lna_boost=True)
    assert _validate_common(config_hf) is config_hf

    config_lf = _fsk_config(frequency=433920000, lna_boost=True)
    with pytest.raises(cv.Invalid, match="lna_boost is only available for HF band"):
        _validate_common(config_lf)


def test_long_packet_define(
    generate_main: Callable[[str | Path], str],
    component_config_path: Callable[[str], Path],
) -> None:
    """Long packet support is only compiled in for a config that uses it."""
    main_cpp = generate_main(component_config_path("long_packet.yaml"))
    assert "USE_SX127X_LONG_PACKET" in {d.name for d in CORE.defines}
    assert "->set_payload_length_lambda(" in main_cpp
    assert "->set_dio1_pin(" in main_cpp


@pytest.mark.parametrize(
    ("config_file", "size"),
    [
        ("long_packet.yaml", 1024),
        ("long_packet_100.yaml", 255),
        ("long_packet_two_radios.yaml", 1024),
    ],
)
def test_long_packet_buffer_size(
    generate_main: Callable[[str | Path], str],
    component_config_path: Callable[[str], Path],
    config_file: str,
    size: int,
) -> None:
    """One define sized for the longest packet, and never below the 255 bytes of a short packet."""
    generate_main(component_config_path(config_file))
    sizes = [
        str(d.value) for d in CORE.defines if d.name == "SX127X_LONG_PACKET_BUFFER_SIZE"
    ]
    assert sizes == [str(size)]
    assert [d.name for d in CORE.defines].count("USE_SX127X_LONG_PACKET") == 1


def test_short_packet_has_no_long_packet_define(
    generate_main: Callable[[str | Path], str],
    component_config_path: Callable[[str], Path],
) -> None:
    """A config without long packets leaves the support out."""
    main_cpp = generate_main(component_config_path("packet_tables.yaml"))
    assert "->set_profile(sx127x::RadioProfile{" in main_cpp
    assert "USE_SX127X_LONG_PACKET" not in {d.name for d in CORE.defines}
    assert "->set_dio1_pin(" not in main_cpp
    assert ".bitrate =" not in main_cpp
