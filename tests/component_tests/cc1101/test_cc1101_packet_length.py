"""Tests for cc1101 packet_length validation and fixed buffer codegen."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from esphome.components.cc1101 import _validate_packet_mode
import esphome.config_validation as cv
from esphome.core import CORE, Lambda

LENGTH_LAMBDA = Lambda("return x.size() < 3 ? 0 : x[2] + 12;")


@pytest.mark.parametrize(
    "config",
    [
        {"packet_mode": True, "gdo0_pin": 2, "packet_length": LENGTH_LAMBDA},
        {"packet_mode": True, "gdo0_pin": 2, "packet_length": 1024},
        {"packet_mode": True, "gdo0_pin": 2, "packet_length": 64, "crc_enable": True},
        {"packet_mode": False, "packet_length": 200, "crc_enable": True},
    ],
)
def test_packet_length_valid(config: dict[str, Any]) -> None:
    """Fixed lengths, a lambda, and CRC on packets that fit the FIFO are accepted."""
    assert _validate_packet_mode(config) is config


@pytest.mark.parametrize(
    ("config", "message"),
    [
        (
            {"packet_mode": False, "payload_length": LENGTH_LAMBDA},
            "packet_mode is required when payload_length is a lambda",
        ),
        (
            {"packet_mode": True, "gdo0_pin": 2},
            "payload_length is required when packet_mode is enabled",
        ),
        (
            {
                "packet_mode": True,
                "gdo0_pin": 2,
                "packet_length": 65,
                "crc_enable": True,
            },
            "crc_enable is not supported",
        ),
        (
            {
                "packet_mode": True,
                "gdo0_pin": 2,
                "packet_length": LENGTH_LAMBDA,
                "crc_enable": True,
            },
            "crc_enable is not supported",
        ),
    ],
)
def test_packet_length_invalid(config: dict[str, Any], message: str) -> None:
    """Invalid packet_length combinations are rejected with a clear message."""
    with pytest.raises(cv.Invalid, match=message):
        _validate_packet_mode(config)


def test_long_packet_buffer_define_and_byte_view(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "cc1101_long.yaml"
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
cc1101:
  - id: radio_fixed
    cs_pin: 12
    gdo0_pin: 26
    packet_mode: true
    packet_length: 200
  - id: radio_lambda
    cs_pin: 14
    gdo0_pin: 27
    packet_mode: true
    packet_length: !lambda |-
      if (x.size() < 3) return 0;
      return x[2] + 12;
    on_packet:
      then:
        - lambda: 'ESP_LOGD("cc1101", "%u", x.size());'
"""
    )
    main_cpp = generate_main(config_file)
    assert "ByteView x" in main_cpp
    assert "->set_payload_length_lambda(" in main_cpp
    assert [d.name for d in CORE.defines].count("USE_CC1101_LONG_PACKET") == 1
    sizes = [
        str(d.value) for d in CORE.defines if d.name == "CC1101_LONG_PACKET_BUFFER_SIZE"
    ]
    assert sizes == ["1024"]
