#pragma once

#include "esphome/components/radio_common/radio_transport.h"
#include "esphome/components/sx1231/sx1231.h"

namespace esphome::sx1231 {

using SX1231Transport = radio_common::RadioTransport<SX1231, SX1231Listener>;

}  // namespace esphome::sx1231
