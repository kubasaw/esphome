#pragma once

#include "esphome/components/cc1101/cc1101.h"
#include "esphome/components/packet_interface/radio_link.h"
#include <cmath>

namespace esphome::cc1101 {

class CC1101LinkListener : public CC1101Listener {
 public:
  using CC1101Listener::on_packet;
  void on_packet(std::span<const uint8_t> packet, float /*freq_offset*/, float rssi, uint8_t /*lqi*/) final {
    this->on_packet(packet, rssi, NAN);
  }
  virtual void on_packet(std::span<const uint8_t> packet, float rssi, float snr) = 0;
};

using CC1101PacketInterface =
    packet_interface::RadioLink<CC1101Component, CC1101LinkListener, CC1101Error, CC1101_RX_FIFO_SIZE>;

}  // namespace esphome::cc1101
