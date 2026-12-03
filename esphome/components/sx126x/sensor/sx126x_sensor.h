#pragma once

#include "esphome/components/radio_common/noise_floor_sensor.h"
#include "../sx126x.h"

namespace esphome::sx126x {

class SX126xSensor final : public radio_common::NoiseFloorSensor<SX126x> {
 public:
  using NoiseFloorSensor::NoiseFloorSensor;
  void dump_config() override { this->dump_config_("sx126x.sensor", "SX126X"); }
};

}  // namespace esphome::sx126x
