"""Tests for sx126x long-packet validation and code generation."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from esphome.components.sx126x import (
    FSK_SCHEMA,
    LORA_SCHEMA,
    _validate_fsk,
    is_long_packet,
)
import esphome.config_validation as cv
from esphome.core import CORE, Lambda

LENGTH_LAMBDA = Lambda("return x.size() < 3 ? 0 : x[2] + 12;")


def _fsk_config(**overrides: Any) -> dict[str, Any]:
    config: dict[str, Any] = {
        "modulation": "FSK",
        "preamble_detect": 2,
        "sync_value": [0x54, 0x3D],
        "payload_length": 0,
        "crc_enable": False,
    }
    config.update(overrides)
    return config


@pytest.mark.parametrize(
    "overrides",
    [
        {"payload_length": 255, "crc_enable": True},
        {"payload_length": 256, "crc_enable": False},
        {"payload_length": 1024, "crc_enable": False},
        {"payload_length": LENGTH_LAMBDA, "crc_enable": False},
    ],
)
def test_payload_length_valid(overrides: dict[str, Any]) -> None:
    config = _fsk_config(**overrides)
    assert _validate_fsk(config) is config


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"payload_length": 256, "crc_enable": True}, "crc_enable is not available"),
        (
            {"payload_length": LENGTH_LAMBDA, "crc_enable": True},
            "crc_enable is not available",
        ),
    ],
)
def test_payload_length_invalid(overrides: dict[str, Any], message: str) -> None:
    with pytest.raises(cv.Invalid, match=message):
        _validate_fsk(_fsk_config(**overrides))


def test_lora_payload_length_limit() -> None:
    lora_validator = next(
        v for k, v in LORA_SCHEMA.schema.items() if str(k) == "payload_length"
    )
    assert lora_validator(255) == 255
    with pytest.raises(cv.Invalid):
        lora_validator(256)

    fsk_validator = next(
        v for k, v in FSK_SCHEMA.schema.items() if str(k) == "payload_length"
    )
    assert fsk_validator(1024) == 1024
    with pytest.raises(cv.Invalid):
        fsk_validator(1025)
    assert not is_long_packet({"modulation": "LORA", "payload_length": 255})


def test_long_packet_codegen_and_defines(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "long_packet.yaml"
    config_file.write_text(
        """
esphome:
  name: test
esp32:
  board: esp32dev
spi:
  clk_pin: 18
  mosi_pin: 23
  miso_pin: 19
sx126x:
  - id: radio_fixed
    cs_pin: 12
    rst_pin: 13
    busy_pin: 25
    dio1_pin: 26
    frequency: 868.95MHz
    hw_version: sx1262
    modulation: FSK
    bandwidth: 234_3kHz
    rf_switch: true
    sync_value: [0x54, 0x3D]
    payload_length: 300
  - id: radio_lambda
    cs_pin: 14
    rst_pin: 15
    busy_pin: 27
    dio1_pin: 32
    frequency: 868.95MHz
    hw_version: sx1262
    modulation: FSK
    bandwidth: 234_3kHz
    rf_switch: true
    sync_value: [0x54, 0x3D]
    payload_length: !lambda |-
      if (x.size() < 3) return 0;
      return x[2] + 12;
"""
    )
    main_cpp = generate_main(config_file)
    assert "->set_payload_length(300);" in main_cpp
    assert "->set_payload_length_lambda(" in main_cpp
    assert [d.name for d in CORE.defines].count("USE_SX126X_LONG_PACKET") == 1
    sizes = [
        str(d.value) for d in CORE.defines if d.name == "SX126X_LONG_PACKET_BUFFER_SIZE"
    ]
    assert sizes == ["1024"]


def test_short_packet_has_no_long_packet_define(
    generate_main: Callable[[str | Path], str],
    component_config_path: Callable[[str], Path],
) -> None:
    generate_main(component_config_path("packet_tables.yaml"))
    assert "USE_SX126X_LONG_PACKET" not in {d.name for d in CORE.defines}
