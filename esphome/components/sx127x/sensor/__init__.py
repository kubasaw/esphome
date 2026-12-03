import esphome.codegen as cg
from esphome.components.radio_common import (
    new_noise_floor_sensor,
    noise_floor_sensor_schema,
)
from esphome.types import ConfigType

from .. import CONF_SX127X_ID, SX127x, sx127x_ns

AUTO_LOAD = ["radio_common"]
DEPENDENCIES = ["sx127x"]

SX127xSensor = sx127x_ns.class_(
    "SX127xSensor", cg.PollingComponent, cg.Parented.template(SX127x)
)

CONFIG_SCHEMA = noise_floor_sensor_schema(SX127xSensor, CONF_SX127X_ID, SX127x)


async def to_code(config: ConfigType) -> None:
    await new_noise_floor_sensor(config, CONF_SX127X_ID)
