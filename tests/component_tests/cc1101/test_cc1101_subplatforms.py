"""Tests for cc1101 sensor, packet_interface, and packet_transport sub-platforms."""

from collections.abc import Callable
from pathlib import Path


def test_cc1101_sensor_and_packet_interface_codegen(
    generate_main: Callable[[str | Path], str],
    tmp_path: Path,
) -> None:
    config_file = tmp_path / "cc1101_subplatforms.yaml"
    config_file.write_text(
        """
esphome:
  name: test-cc1101-sub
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
  frequency: 868MHz
  modulation: GFSK
  bitrate: 38400
  packet_mode: true
  payload_length: 0
  crc_enable: true
sensor:
  - platform: cc1101
    cc1101_id: radio
    noise_floor:
      name: CC1101 Noise Floor
packet_interface:
  - platform: cc1101
    id: cc1101_link
    cc1101_id: radio
    max_packet_size: 63
    addressing:
      address: 0x0001
      destination: 0x0002
packet_transport:
  - platform: cc1101
    id: cc1101_transport
    cc1101_id: radio
    providers:
      - name: other-device
"""
    )
    main_cpp = generate_main(config_file)
    assert "cc1101::CC1101Sensor(" in main_cpp
    assert "cc1101::CC1101PacketInterface(" in main_cpp
    assert "cc1101::CC1101Transport(" in main_cpp
