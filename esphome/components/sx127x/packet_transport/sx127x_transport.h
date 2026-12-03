#pragma once

#include "esphome/components/radio_common/radio_transport.h"
#include "esphome/components/sx127x/sx127x.h"

namespace esphome::sx127x {

using SX127xTransport = radio_common::RadioTransport<SX127x, SX127xListener, SX127X_MAX_PACKET_SIZE>;

}  // namespace esphome::sx127x
