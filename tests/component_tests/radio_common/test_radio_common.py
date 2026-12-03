"""Tests for shared radio_common helpers and noise floor sensor codegen."""

from collections.abc import Callable
from pathlib import Path

import pytest

from esphome.components.radio_common import (
    MAX_LONG_PACKET_LENGTH,
    is_long_packet_length,
    long_packet_buffer_size,
    validate_packet_data,
    validate_raw_data,
)
import esphome.config_validation as cv
from esphome.core import Lambda


def test_validate_raw_data() -> None:
    assert validate_raw_data("abc") == b"abc"
    assert validate_raw_data([0x01, 0xFF]) == [1, 255]
    with pytest.raises(cv.Invalid):
        validate_raw_data(123)


def test_validate_packet_data() -> None:
    validator = validate_packet_data(4)
    assert validator("abcd") == b"abcd"
    assert validator([0x01]) == [1]
    with pytest.raises(cv.Invalid):
        validator("")
    with pytest.raises(cv.Invalid):
        validator("abcde")


def test_long_packet_helpers() -> None:
    lam = Lambda("return 10;")
    assert not is_long_packet_length(0, 64)
    assert not is_long_packet_length(64, 64)
    assert not is_long_packet_length(None, 64)
    assert is_long_packet_length(65, 64)
    assert is_long_packet_length(lam, 64)
    assert long_packet_buffer_size(100) == 100
    assert long_packet_buffer_size(lam) == MAX_LONG_PACKET_LENGTH


def test_noise_floor_sensor_codegen(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "noise_floor.yaml"
    config_file.write_text(
        """
esphome:
  name: test-noise-floor
esp32:
  board: esp32dev
spi:
  clk_pin: GPIO18
  mosi_pin: GPIO23
  miso_pin: GPIO19
sx126x:
  id: radio_126x
  cs_pin: GPIO5
  rst_pin: GPIO14
  busy_pin: GPIO26
  dio1_pin: GPIO27
  hw_version: sx1262
  frequency: 868MHz
  modulation: LORA
  rf_switch: true
sx127x:
  id: radio_127x
  cs_pin: GPIO4
  rst_pin: GPIO12
  dio0_pin: GPIO25
  frequency: 868MHz
  modulation: LORA
  preamble_size: 8
sensor:
  - platform: sx126x
    sx126x_id: radio_126x
    noise_floor:
      name: SX126x Noise Floor
  - platform: sx127x
    sx127x_id: radio_127x
    noise_floor:
      name: SX127x Noise Floor
"""
    )
    main_cpp = generate_main(config_file)
    assert "sx126x::SX126xSensor(" in main_cpp
    assert "sx127x::SX127xSensor(" in main_cpp
    assert "->set_sample_storage(" in main_cpp
