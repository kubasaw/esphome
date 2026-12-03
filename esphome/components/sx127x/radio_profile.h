#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <span>

namespace esphome::sx127x {

enum SX127xBw : uint8_t {
  SX127X_BW_2_6,
  SX127X_BW_3_1,
  SX127X_BW_3_9,
  SX127X_BW_5_2,
  SX127X_BW_6_3,
  SX127X_BW_7_8,
  SX127X_BW_10_4,
  SX127X_BW_12_5,
  SX127X_BW_15_6,
  SX127X_BW_20_8,
  SX127X_BW_25_0,
  SX127X_BW_31_3,
  SX127X_BW_41_7,
  SX127X_BW_50_0,
  SX127X_BW_62_5,
  SX127X_BW_83_3,
  SX127X_BW_100_0,
  SX127X_BW_125_0,
  SX127X_BW_166_7,
  SX127X_BW_200_0,
  SX127X_BW_250_0,
  SX127X_BW_500_0,
};

struct RadioProfile {
  uint32_t bitrate{4800};
  uint32_t deviation{5000};
  uint32_t frequency{0};
  float rx_floor{-94.0f};
  uint16_t preamble_size{0};
  SX127xBw afc_bandwidth{SX127X_BW_50_0};
  SX127xBw bandwidth{SX127X_BW_125_0};
  uint8_t coding_rate{0};
  uint8_t modulation{0};
  uint8_t pa_pin{0};
  uint8_t pa_power{17};
  uint8_t pa_ramp{0};
  uint8_t preamble_detect{0};
  uint8_t preamble_errors{0};
  uint8_t preamble_polarity{0xAA};
  uint8_t shaping{0};
  uint8_t spreading_factor{7};
  bool auto_cal{true};
  bool bitsync{false};
  bool crc_enable{false};
  bool lna_boost{false};
  bool packet_mode{false};
  bool rx_start{true};
  std::array<uint8_t, 8> sync_value{};
  uint8_t sync_size{0};
  void set_sync_value(std::span<const uint8_t> bytes) {
    this->sync_size = std::min(bytes.size(), this->sync_value.size());
    std::copy_n(bytes.begin(), this->sync_size, this->sync_value.begin());
  }
};

}  // namespace esphome::sx127x
