#pragma once

#include "esphome/components/packet_transport/packet_transport.h"
#include "esphome/core/component.h"
#include <span>
#include <vector>

namespace esphome::radio_common {

template<typename Radio, typename Listener, size_t MaxReceiveSize = 0>
class RadioTransport final : public packet_transport::PacketTransport, public Parented<Radio>, public Listener {
 public:
  void setup() override {
    PacketTransport::setup();
    this->parent_->register_listener(this);
  }
  void on_packet(std::span<const uint8_t> packet, float /*rssi*/, float /*snr*/) override { this->process_(packet); }
  float get_setup_priority() const override { return setup_priority::AFTER_WIFI; }

 protected:
  void send_packet(const std::vector<uint8_t> &buf) const override { this->parent_->transmit_packet(buf); }
  bool should_send() override { return true; }
  size_t get_max_packet_size() override { return this->parent_->get_max_packet_size(); }
  size_t get_max_receive_size() override {
    if constexpr (MaxReceiveSize > 0) {
      return MaxReceiveSize;
    } else {
      return PacketTransport::get_max_receive_size();
    }
  }
};

}  // namespace esphome::radio_common
