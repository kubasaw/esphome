"""Validate sx126x schema, sync-word limit, and rx_boost/use_dcdc options."""

from collections.abc import Callable
from pathlib import Path

import pytest

from esphome.components.sx126x import (
    BASE_SCHEMA,
    CONF_SYNC_VALUE,
    FSK_SCHEMA,
    LORA_SCHEMA,
)
import esphome.config_validation as cv


@pytest.mark.parametrize("size", [0, 1, 2, 8])
def test_supported_sync_lengths(size: int) -> None:
    value = [0x14] * size
    assert BASE_SCHEMA.schema[CONF_SYNC_VALUE](value) == value


@pytest.mark.parametrize("size", [9, 256])
def test_oversized_sync_word(size: int) -> None:
    with pytest.raises(cv.Invalid, match="at most 8"):
        BASE_SCHEMA.schema[CONF_SYNC_VALUE]([0x14] * size)


def test_modulation_specific_keys() -> None:
    assert "spreading_factor" in LORA_SCHEMA.schema
    assert "coding_rate" in LORA_SCHEMA.schema
    assert "bitrate" not in LORA_SCHEMA.schema
    assert "whitening_enable" not in LORA_SCHEMA.schema

    assert "bitrate" in FSK_SCHEMA.schema
    assert "deviation" in FSK_SCHEMA.schema
    assert "whitening_enable" in FSK_SCHEMA.schema
    assert "spreading_factor" not in FSK_SCHEMA.schema
    assert "coding_rate" not in FSK_SCHEMA.schema


def test_rx_boost_and_use_dcdc_codegen(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "sx126x_options.yaml"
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
  cs_pin: 12
  rst_pin: 13
  busy_pin: 25
  dio1_pin: 26
  frequency: 868.95MHz
  hw_version: sx1262
  modulation: FSK
  bandwidth: 234_3kHz
  rf_switch: true
  rx_boost: true
  use_dcdc: true
  sync_value: [0x54, 0x3D]
"""
    )
    main_cpp = generate_main(config_file)
    assert "->set_profile(sx126x::RadioProfile{" in main_cpp
    assert ".rx_boost = true," in main_cpp
    assert ".use_dcdc = true," in main_cpp
    assert ".sync_value = {0x54, 0x3D}," in main_cpp
    assert ".sync_size = 2," in main_cpp
    assert ".spreading_factor =" not in main_cpp
