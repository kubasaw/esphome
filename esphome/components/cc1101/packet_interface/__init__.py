from esphome.components import packet_interface
from esphome.components.packet_interface import CONF_MAX_PACKET_SIZE
from esphome.components.packet_interface.radio_link import (
    new_radio_link,
    radio_link_final_validate,
    radio_link_schema,
)
import esphome.config_validation as cv
from esphome.types import ConfigType

from .. import (
    CONF_CC1101_ID,
    CONF_PACKET_MODE,
    CONF_PAYLOAD_LENGTH,
    CONF_SYNC_MODE,
    CC1101Component,
    CC1101Listener,
    ns,
)

DEPENDENCIES = ["cc1101"]

# Variable length mode reserves 1 byte in the 64 byte FIFO for the length byte
CC1101_MAX_LINK_PACKET_SIZE = 63

CC1101PacketInterface = ns.class_(
    "CC1101PacketInterface", packet_interface.PacketInterface, CC1101Listener
)

CONFIG_SCHEMA = radio_link_schema(
    CC1101PacketInterface, CONF_CC1101_ID, CC1101Component
)


def _check_cc1101(config: ConfigType, radio: ConfigType) -> None:
    if not radio.get(CONF_PACKET_MODE, False):
        raise cv.Invalid(
            f"The radio's '{CONF_PACKET_MODE}' must be true, as a link sends packets",
            path=[CONF_CC1101_ID],
        )
    if radio.get(CONF_SYNC_MODE) == "None":
        raise cv.Invalid(
            f"The radio's '{CONF_SYNC_MODE}' cannot be 'None', as the link needs sync detection",
            path=[CONF_CC1101_ID],
        )
    if config[CONF_MAX_PACKET_SIZE] > CC1101_MAX_LINK_PACKET_SIZE:
        raise cv.Invalid(
            f"CC1101 sends at most {CC1101_MAX_LINK_PACKET_SIZE} bytes in variable length mode",
            path=[CONF_MAX_PACKET_SIZE],
        )


def _receive_limit(radio: ConfigType) -> int:
    return CC1101_MAX_LINK_PACKET_SIZE


FINAL_VALIDATE_SCHEMA = radio_link_final_validate(
    CONF_CC1101_ID, CONF_PAYLOAD_LENGTH, None, _check_cc1101, _receive_limit
)


async def to_code(config: ConfigType) -> None:
    await new_radio_link(config, CONF_CC1101_ID, _receive_limit)
