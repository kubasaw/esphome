#pragma once

#include "esphome/components/cc1101/cc1101.h"
#include "esphome/components/radio_common/radio_transport.h"

namespace esphome::cc1101 {

class CC1101TransportListener : public CC1101Listener {
 public:
  using CC1101Listener::on_packet;
  void on_packet(std::span<const uint8_t> packet, float /*freq_offset*/, float rssi, uint8_t /*lqi*/) final {
    this->on_packet(packet, rssi, 0.0f);
  }
  virtual void on_packet(std::span<const uint8_t> packet, float rssi, float snr) = 0;
};

using CC1101Transport = radio_common::RadioTransport<CC1101Component, CC1101TransportListener, CC1101_RX_FIFO_SIZE>;

}  // namespace esphome::cc1101
