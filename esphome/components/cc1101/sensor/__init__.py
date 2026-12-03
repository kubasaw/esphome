import esphome.codegen as cg
from esphome.components.radio_common import (
    new_noise_floor_sensor,
    noise_floor_sensor_schema,
)
from esphome.types import ConfigType

from .. import CONF_CC1101_ID, CC1101Component, ns

AUTO_LOAD = ["radio_common"]
DEPENDENCIES = ["cc1101"]

CC1101Sensor = ns.class_(
    "CC1101Sensor", cg.PollingComponent, cg.Parented.template(CC1101Component)
)

CONFIG_SCHEMA = noise_floor_sensor_schema(CC1101Sensor, CONF_CC1101_ID, CC1101Component)


async def to_code(config: ConfigType) -> None:
    await new_noise_floor_sensor(config, CONF_CC1101_ID)
