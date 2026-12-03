#pragma once

#include "esphome/core/component.h"
#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/components/spi/spi.h"
#include "esphome/core/automation.h"
#include "esphome/core/defines.h"
#include "cc1101defs.h"
#include <array>
#include <span>
#include <vector>

namespace esphome::cc1101 {

static constexpr size_t CC1101_RX_FIFO_SIZE = 64;
#if defined(USE_CC1101_LONG_PACKET) && defined(CC1101_LONG_PACKET_BUFFER_SIZE)
static constexpr size_t CC1101_PACKET_BUFFER_SIZE = CC1101_LONG_PACKET_BUFFER_SIZE;
#else
static constexpr size_t CC1101_PACKET_BUFFER_SIZE = CC1101_RX_FIFO_SIZE;
#endif

enum class CC1101Error { NONE = 0, TIMEOUT, PARAMS, CRC_ERROR, FIFO_OVERFLOW, PLL_LOCK };
using packet_length_func_t = int32_t (*)(ByteView);

class CC1101Listener {
 public:
  // Called from loop(); the packet is borrowed until this returns
  virtual void on_packet(std::span<const uint8_t> packet, float freq_offset, float rssi, uint8_t lqi);
  // Listeners written for the vector signature keep compiling; the span form above forwards to it.
  // When the vector form is removed, make the span form pure virtual again.
  ESPDEPRECATED("Override on_packet(std::span<const uint8_t>, float, float, uint8_t) instead. Removed in 2027.6.0",
                "2026.12.0")
  virtual void on_packet(const std::vector<uint8_t> & /*packet*/, float /*freq_offset*/, float /*rssi*/,
                         uint8_t /*lqi*/) {}
};

class CC1101Component final : public Component,
                              public spi::SPIDevice<spi::BIT_ORDER_MSB_FIRST, spi::CLOCK_POLARITY_LOW,
                                                    spi::CLOCK_PHASE_LEADING, spi::DATA_RATE_1MHZ> {
 public:
  CC1101Component();

  void setup() override;
  void loop() override;
  void dump_config() override;
  void configure();

  // Actions (set_mode_* aligned with sx126x/sx127x; legacy names kept for compatibility)
  void begin_tx();
  void begin_rx();
  void reset();
  void set_idle();
  void power_down();
  void wake_up();
  void set_mode_tx() { this->begin_tx(); }
  void set_mode_rx() { this->begin_rx(); }
  void set_mode_standby() { this->set_idle(); }
  void set_mode_sleep() { this->power_down(); }

  // GDO Pin Configuration
  void set_gdo0_pin(InternalGPIOPin *pin) { this->gdo0_pin_ = pin; }

  // Precomputed register + PA initialization from Python codegen
  void set_initial_config(const uint8_t *regs_progmem, uint8_t pa_byte, float requested_power, float effective_power);

  // Runtime configuration setters (aligned aliases + legacy names for cc1101.set_* actions)
  void set_pa_power(float value) { this->set_output_power(value); }
  void set_bandwidth(float value) { this->set_filter_bandwidth(value); }
  void set_deviation(float value) { this->set_fsk_deviation(value); }
  void set_modulation(Modulation value) { this->set_modulation_type(value); }
  void set_bitrate(float value) {
    const float symbol_rate =
        static_cast<Modulation>(this->state_.MOD_FORMAT) == Modulation::MODULATION_4_FSK ? value / 2.0f : value;
    this->set_symbol_rate(symbol_rate);
  }
  void set_payload_length(uint16_t value) { this->set_packet_length(value); }
#ifdef USE_CC1101_LONG_PACKET
  void set_payload_length_lambda(packet_length_func_t func) { this->set_packet_length_lambda(func); }
#endif
  void set_output_power(float value);
  void set_rx_attenuation(RxAttenuation value);
  void set_dc_blocking_filter(bool value);
  void set_frequency(float value);
  void set_if_frequency(float value);
  void set_filter_bandwidth(float value);
  void set_channel(uint8_t value);
  void set_channel_spacing(float value);
  void set_fsk_deviation(float value);
  void set_msk_deviation(uint8_t value);
  void set_symbol_rate(float value);
  void set_modulation_type(Modulation value);
  void set_manchester(bool value);

  // Packet mode settings
  void set_packet_mode(bool value);
  void set_packet_length(uint16_t value);
#ifdef USE_CC1101_LONG_PACKET
  void set_packet_length_lambda(packet_length_func_t func);
#endif

  // Packet mode operations
  size_t get_max_packet_size() const;
  bool is_receiving();
  // The power on the channel, in dBm, while the radio listens with no packet arriving; NAN otherwise
  float get_rssi_instant();
  CC1101Error transmit_packet(const std::vector<uint8_t> &packet) {
    return this->transmit_packet(packet.data(), packet.size());
  }
  CC1101Error transmit_packet(const uint8_t *data, size_t len);
  void register_listener(CC1101Listener *listener) { this->listeners_.push_back(listener); }
  Trigger<ByteView, float, float, uint8_t> *get_packet_trigger() { return &this->packet_trigger_; }

 protected:
  // Packet handling
  void call_listeners_(std::span<const uint8_t> packet, float freq_offset, float rssi, uint8_t lqi);
  void configure_packet_mode_();
  void reconfigure_packet_length_();
  float symbol_rate_() const;
#ifdef USE_CC1101_LONG_PACKET
  bool is_long_packet_mode_() const;
  void arm_length_(uint16_t length);
  void reset_long_packet_rx_();
  void restart_long_packet_rx_();
  void loop_long_packet_();
  void handle_long_packet_(uint8_t rx_bytes);
  void finish_long_packet_();
  void maybe_switch_long_packet_to_fixed_();
#endif

  // Low-level Helpers
  uint8_t strobe_(Command cmd);
  void write_registers_();
  void write_(Register reg);
  void write_(Register reg, uint8_t value);
  void write_(Register reg, const uint8_t *buffer, size_t length);
  void read_(Register reg);
  void read_(Register reg, uint8_t *buffer, size_t length);

  // State Management
  bool wait_for_state_(State target_state, uint32_t timeout_ms = 100);
  bool enter_calibrated_(State target_state, Command cmd);
  void enter_idle_();
  bool enter_rx_();
  bool enter_tx_();

  InternalGPIOPin *gdo0_pin_{nullptr};
  float output_power_requested_{10.0f};
  float output_power_effective_{10.0f};
  Trigger<ByteView, float, float, uint8_t> packet_trigger_;
  std::vector<CC1101Listener *> listeners_;
  alignas(4) std::array<uint8_t, CC1101_PACKET_BUFFER_SIZE> packet_;
#ifdef USE_CC1101_LONG_PACKET
  packet_length_func_t packet_length_func_{nullptr};
  uint32_t packet_last_byte_ms_{0};
#endif
  uint16_t chip_id_{0};
  uint16_t packet_length_{0};
#ifdef USE_CC1101_LONG_PACKET
  uint16_t packet_received_length_{0};
  uint16_t packet_expected_length_{0};
#endif
  CC1101State state_;
  uint8_t pa_table_[PA_TABLE_SIZE]{};
#ifdef USE_CC1101_LONG_PACKET
  HighFrequencyLoopRequester high_freq_;
  int8_t long_packet_rssi_{0};  // raw RSSI register
#endif
  bool initialized_{false};
  bool packet_mode_{false};
  bool sleeping_{false};
  bool registers_dirty_{false};
};

}  // namespace esphome::cc1101
