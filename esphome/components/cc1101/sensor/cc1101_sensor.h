#pragma once

#include "esphome/components/radio_common/noise_floor_sensor.h"
#include "../cc1101.h"

namespace esphome::cc1101 {

class CC1101Sensor final : public radio_common::NoiseFloorSensor<CC1101Component> {
 public:
  using NoiseFloorSensor::NoiseFloorSensor;
  void dump_config() override { this->dump_config_("cc1101.sensor", "CC1101"); }
};

}  // namespace esphome::cc1101
