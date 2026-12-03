#pragma once

#include "esphome/components/radio_common/radio_transport.h"
#include "esphome/components/sx126x/sx126x.h"
#include "esphome/components/sx126x/sx126x_commands.h"

namespace esphome::sx126x {

using SX126xTransport = radio_common::RadioTransport<SX126x, SX126xListener, SX126X_MAX_PACKET_SIZE>;

}  // namespace esphome::sx126x
