#pragma once

#include "esphome/components/radio_common/noise_floor_sensor.h"
#include "../sx127x.h"

namespace esphome::sx127x {

class SX127xSensor final : public radio_common::NoiseFloorSensor<SX127x> {
 public:
  using NoiseFloorSensor::NoiseFloorSensor;
  void dump_config() override { this->dump_config_("sx127x.sensor", "SX127X"); }
};

}  // namespace esphome::sx127x
