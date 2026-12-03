import esphome.codegen as cg
from esphome.components.radio_common import (
    new_noise_floor_sensor,
    noise_floor_sensor_schema,
)
from esphome.types import ConfigType

from .. import CONF_SX126X_ID, SX126x, sx126x_ns

AUTO_LOAD = ["radio_common"]
DEPENDENCIES = ["sx126x"]

SX126xSensor = sx126x_ns.class_(
    "SX126xSensor", cg.PollingComponent, cg.Parented.template(SX126x)
)

CONFIG_SCHEMA = noise_floor_sensor_schema(SX126xSensor, CONF_SX126X_ID, SX126x)


async def to_code(config: ConfigType) -> None:
    await new_noise_floor_sensor(config, CONF_SX126X_ID)
