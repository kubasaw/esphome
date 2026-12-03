"""Tests for CC1101 compile-time register and PA table calculation."""

from collections.abc import Callable
from pathlib import Path
import re

import pytest

from esphome.components.cc1101.registers import (
    DEFAULT_REGS,
    NUM_CONFIG_REGISTERS,
    XTAL_FREQUENCY,
    compute_pa_setting,
    compute_registers,
    split_float,
)


def test_default_regs_length_and_key_values() -> None:
    assert len(DEFAULT_REGS) == NUM_CONFIG_REGISTERS == 47
    assert DEFAULT_REGS[0x00] == 0x0D  # IOCFG2
    assert DEFAULT_REGS[0x04] == 0xD3  # SYNC1
    assert DEFAULT_REGS[0x05] == 0x91  # SYNC0
    assert DEFAULT_REGS[0x08] == 0x76  # PKTCTRL0 (WHITE|ASYNC|CRC|INF)
    assert DEFAULT_REGS[0x2E] == 0x0B  # TEST0


def test_compute_registers_wmbus_868mhz() -> None:
    regs, pa_byte, effective_power = compute_registers(
        {
            "frequency": 868_950_000.0,
            "modulation_type": "2-FSK",
            "symbol_rate": 100_000.0,
            "fsk_deviation": 47_607.0,
            "filter_bandwidth": 325_000.0,
            "sync_mode": "16/16",
            "sync1": 0x54,
            "sync0": 0x3D,
            "manchester": False,
            "whitening": False,
            "crc_enable": False,
            "output_power": 10.0,
        }
    )
    assert len(regs) == NUM_CONFIG_REGISTERS
    # 868.95 MHz -> FREQ = int(868.95e6 * 65536 / 26e6) = 0x216B85
    freq = (regs[0x0D] << 16) | (regs[0x0E] << 8) | regs[0x0F]
    assert freq == int(868_950_000.0 * (1 << 16) / XTAL_FREQUENCY)
    assert regs[0x04] == 0x54
    assert regs[0x05] == 0x3D
    # 2-FSK -> MOD_FORMAT=0, FREND0.PA_POWER=0
    assert (regs[0x12] >> 4) & 0x07 == 0
    assert regs[0x22] & 0x07 == 0
    # 868 MHz at 10 dBm -> 0xC3 (9.6 dBm)
    assert pa_byte == 0xC3
    assert effective_power == pytest.approx(9.6)


@pytest.mark.parametrize(
    ("freq_hz", "target_dbm", "expected_pa", "expected_dbm"),
    [
        (315_000_000.0, 11.0, 0xC0, 10.6),
        (433_920_000.0, 10.0, 0xC0, 9.9),
        (868_000_000.0, 11.0, 0xC0, 10.7),
        (915_000_000.0, 10.0, 0xC0, 9.4),
        (433_920_000.0, -30.0, 0x03, -30.0),
    ],
)
def test_compute_pa_setting_bands(
    freq_hz: float, target_dbm: float, expected_pa: int, expected_dbm: float
) -> None:
    freq_reg = int(freq_hz * (1 << 16) / XTAL_FREQUENCY)
    pa, eff = compute_pa_setting(freq_reg, target_dbm)
    assert pa == expected_pa
    assert eff == pytest.approx(expected_dbm)


def test_split_float_roundtrip() -> None:
    e, m = split_float(100_000.0 * (1 << 28) / XTAL_FREQUENCY, 8)
    reconstructed = ((256.0 + m) * (1 << e) / (1 << 28)) * XTAL_FREQUENCY
    assert reconstructed == pytest.approx(100_000.0, rel=0.005)


def test_precomputed_progmem_table_in_codegen(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "cc1101_two_identical.yaml"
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
  - id: radio_a
    cs_pin: 12
    frequency: 433.92MHz
  - id: radio_b
    cs_pin: 14
    frequency: 433.92MHz
"""
    )
    main_cpp = generate_main(config_file)
    tables = re.findall(
        r"static constexpr uint8_t (cc1101_regs\w*)\[\] PROGMEM =", main_cpp
    )
    # Two radios with identical settings share a single 47-byte PROGMEM table
    assert len(tables) == 1
    assert main_cpp.count(f"->set_initial_config({tables[0]},") == 2
    # Individual setup setters are no longer emitted
    assert "->set_frequency(" not in main_cpp
    assert "->set_symbol_rate(" not in main_cpp
    assert "->set_output_power(" not in main_cpp


def test_4fsk_bitrate_converts_to_half_symbol_rate() -> None:
    regs_2fsk, _, _ = compute_registers({"modulation": "2-FSK", "bitrate": 50_000.0})
    regs_4fsk, _, _ = compute_registers({"modulation": "4-FSK", "bitrate": 100_000.0})
    # 100 kbps 4-FSK = 50 kbaud symbol rate -> identical DRATE_E and DRATE_M
    assert (regs_4fsk[0x10] & 0x0F) == (regs_2fsk[0x10] & 0x0F)
    assert regs_4fsk[0x11] == regs_2fsk[0x11]


def test_aligned_keys_typed_schema_and_set_mode_actions(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    from esphome.components.cc1101 import ASK_OOK_SCHEMA, FSK_SCHEMA, MSK_SCHEMA

    assert "deviation" in FSK_SCHEMA.schema
    assert "msk_deviation" not in FSK_SCHEMA.schema
    assert "msk_deviation" in MSK_SCHEMA.schema
    assert "deviation" not in MSK_SCHEMA.schema
    assert "deviation" not in ASK_OOK_SCHEMA.schema
    assert "filter_length_ask_ook" in ASK_OOK_SCHEMA.schema
    assert "filter_length_fsk_msk" not in ASK_OOK_SCHEMA.schema

    config_file = tmp_path / "cc1101_aligned.yaml"
    config_file.write_text(
        """
esphome:
  name: test
  on_boot:
    then:
      - cc1101.set_mode_rx: radio
      - cc1101.set_mode_tx: radio
      - cc1101.set_mode_standby: radio
      - cc1101.set_mode_sleep: radio
esp32:
  board: esp32dev
spi:
  clk_pin: 18
  mosi_pin: 23
  miso_pin: 19
cc1101:
  id: radio
  cs_pin: 12
  gdo0_pin: 26
  frequency: 868.95MHz
  modulation: 2-FSK
  bitrate: 100000
  deviation: 47.607kHz
  bandwidth: 325kHz
  pa_power: 10
  sync_value: [0x54, 0x3D]
  packet_mode: true
  payload_length: 16
  whitening_enable: false
"""
    )
    main_cpp = generate_main(config_file)
    assert "->set_mode_rx();" in main_cpp
    assert "->set_mode_tx();" in main_cpp
    assert "->set_mode_standby();" in main_cpp
    assert "->set_mode_sleep();" in main_cpp
    assert "->set_payload_length(16);" in main_cpp
