import esphome.codegen as cg
from esphome.components.packet_transport import (
    PacketTransport,
    new_packet_transport,
    transport_schema,
)
import esphome.config_validation as cv
from esphome.cpp_types import PollingComponent
import esphome.final_validate as fv
from esphome.types import ConfigType

from .. import (
    CONF_CC1101_ID,
    CONF_PACKET_MODE,
    CONF_PAYLOAD_LENGTH,
    RX_FIFO_SIZE,
    CC1101Component,
    CC1101Listener,
    _is_long_packet,
    ns,
)

AUTO_LOAD = ["radio_common"]
DEPENDENCIES = ["cc1101"]

CC1101Transport = ns.class_(
    "CC1101Transport", PacketTransport, PollingComponent, CC1101Listener
)

CONFIG_SCHEMA = transport_schema(CC1101Transport).extend(
    {
        cv.GenerateID(CONF_CC1101_ID): cv.use_id(CC1101Component),
    }
)


def _validate_parent(parent_config: ConfigType) -> ConfigType:
    if not parent_config.get(CONF_PACKET_MODE, False):
        raise cv.Invalid(
            f"packet_transport requires '{CONF_PACKET_MODE}: true' on cc1101"
        )
    if _is_long_packet(parent_config.get(CONF_PAYLOAD_LENGTH)):
        raise cv.Invalid(
            f"packet_transport is not supported with {CONF_PAYLOAD_LENGTH} >"
            f" {RX_FIFO_SIZE} or a lambda, long packets are receive-only"
        )
    return parent_config


FINAL_VALIDATE_SCHEMA = cv.Schema(
    {cv.Required(CONF_CC1101_ID): fv.id_declaration_match_schema(_validate_parent)},
    extra=cv.ALLOW_EXTRA,
)


async def to_code(config: ConfigType) -> None:
    var, _ = await new_packet_transport(config)
    await cg.register_parented(var, config[CONF_CC1101_ID])
