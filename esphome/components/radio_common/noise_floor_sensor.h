#pragma once

#include "esphome/core/defines.h"
#ifdef USE_SENSOR

#include "esphome/components/sensor/sensor.h"
#include "esphome/core/application.h"
#include "esphome/core/component.h"
#include "esphome/core/helpers.h"
#include <span>

namespace esphome::radio_common {

// The noise floor: the median of the channel power, sampled while the radio listens with no packet arriving, over
// each update interval. Samples are taken from loop() at the sample interval, into storage sized by code generation.
class NoiseFloorSensorBase : public PollingComponent {
 public:
  NoiseFloorSensorBase(sensor::Sensor *noise_floor_sensor, uint32_t sample_interval_ms)
      : noise_floor_sensor_(noise_floor_sensor), sample_interval_ms_(sample_interval_ms) {}
  void update() override;
  void set_sample_storage(std::span<int16_t> storage) { this->samples_.init(storage); }

 protected:
  bool should_sample_(uint32_t now);
  void add_sample_(float rssi);
  void dump_config_(const char *tag, const char *name);

  sensor::Sensor *noise_floor_sensor_;
  // In half dB, the radio's resolution
  StaticFixedVector<int16_t> samples_;
  uint32_t sample_interval_ms_;
  uint32_t last_sample_ms_{0};
};

template<typename Radio> class NoiseFloorSensor : public NoiseFloorSensorBase, public Parented<Radio> {
 public:
  using NoiseFloorSensorBase::NoiseFloorSensorBase;

  void loop() override {
    if (this->should_sample_(App.get_loop_component_start_time())) {
      this->add_sample_(this->parent_->get_rssi_instant());
    }
  }
};

}  // namespace esphome::radio_common

#endif  // USE_SENSOR
