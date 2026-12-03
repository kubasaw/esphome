#include "noise_floor_sensor.h"

#ifdef USE_SENSOR

#include "esphome/core/log.h"
#include <algorithm>
#include <cmath>

namespace esphome::radio_common {

bool NoiseFloorSensorBase::should_sample_(uint32_t now) {
  if (now - this->last_sample_ms_ < this->sample_interval_ms_ || this->samples_.size() == this->samples_.capacity()) {
    return false;
  }
  this->last_sample_ms_ = now;
  return true;
}

void NoiseFloorSensorBase::add_sample_(float rssi) {
  if (!std::isnan(rssi)) {
    this->samples_.push_back(static_cast<int16_t>(lroundf(rssi * 2)));
  }
}

void NoiseFloorSensorBase::update() {
  if (this->samples_.empty()) {
    // Not listening for the whole interval
    this->noise_floor_sensor_->publish_state(NAN);
    return;
  }
  auto *upper = this->samples_.begin() + this->samples_.size() / 2;
  std::nth_element(this->samples_.begin(), upper, this->samples_.end());
  // In quarter dB: twice the middle sample, or the sum of the two middle samples for an even count
  int sum = *upper * 2;
  if (this->samples_.size() % 2 == 0) {
    sum = *upper + *std::max_element(this->samples_.begin(), upper);
  }
  this->noise_floor_sensor_->publish_state(sum / 4.0f);
  this->samples_.clear();
}

void NoiseFloorSensorBase::dump_config_(const char *tag, const char *name) {
  ESP_LOGCONFIG(tag,
                "%s Sensor:\n"
                "  Sample Interval: %" PRIu32 " ms",
                name, this->sample_interval_ms_);
  log_update_interval(tag, this);
  log_sensor(tag, "  ", LOG_STR_LITERAL("Noise Floor"), this->noise_floor_sensor_);
}

}  // namespace esphome::radio_common

#endif  // USE_SENSOR
