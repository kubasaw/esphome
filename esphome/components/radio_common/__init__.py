"""Shared helpers for packet radio transceiver components."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from esphome import automation
import esphome.codegen as cg
from esphome.components import sensor
from esphome.components.const import CONF_NOISE_FLOOR, CONF_SAMPLE_INTERVAL
import esphome.config_validation as cv
from esphome.const import (
    CONF_DATA,
    CONF_FREQUENCY,
    CONF_ID,
    CONF_UPDATE_INTERVAL,
    DEVICE_CLASS_SIGNAL_STRENGTH,
    ENTITY_CATEGORY_DIAGNOSTIC,
    SCHEDULER_DONT_RUN,
    STATE_CLASS_MEASUREMENT,
    UNIT_DECIBEL_MILLIWATT,
)
from esphome.core import CORE, core_data_accessor
from esphome.cpp_generator import MockObjClass
from esphome.schema_extractors import SCHEMA_EXTRACT, schema_extractor
from esphome.types import ConfigType

CODEOWNERS = ["@kubasaw"]
DOMAIN = "radio_common"

MAX_LONG_PACKET_LENGTH = 1024
# Samples kept for one noise floor update; each is two bytes
MAX_NOISE_FLOOR_SAMPLES = 1000

radio_common_ns = cg.esphome_ns.namespace("radio_common")
NoiseFloorSensorBase = radio_common_ns.class_(
    "NoiseFloorSensorBase", cg.PollingComponent
)
NoiseFloorSensor = radio_common_ns.class_("NoiseFloorSensor", NoiseFloorSensorBase)


@dataclass
class _RadioCommonData:
    long_packet_domains: set[str] = field(default_factory=set)


_get_data = core_data_accessor(DOMAIN, _RadioCommonData)


@schema_extractor("schema")
def validate_raw_data(value: Any) -> bytes | list[int]:
    if value is SCHEMA_EXTRACT:
        return cv.ensure_list(cv.hex_uint8_t)
    if isinstance(value, str):
        return value.encode("utf-8")
    if isinstance(value, list):
        return cv.Schema([cv.hex_uint8_t])(value)
    raise cv.Invalid(
        "data must either be a string wrapped in quotes or a list of bytes"
    )


def validate_packet_data(
    max_size: int, *, min_size: int = 1
) -> Callable[[Any], bytes | list[int]]:
    return cv.All(validate_raw_data, cv.Length(min=min_size, max=max_size))


def is_long_packet_length(length: Any, fifo_size: int) -> bool:
    """Whether length exceeds the radio FIFO or is determined by a lambda."""
    return cg.is_template(length) or (length or 0) > fifo_size


def long_packet_buffer_size(
    length: Any, max_length: int = MAX_LONG_PACKET_LENGTH
) -> int:
    """The largest packet a long packet config receives."""
    return max_length if cg.is_template(length) else length


def add_long_packet_defines(
    domain: str,
    define_prefix: str,
    is_long_fn: Callable[[ConfigType], bool],
    length_key: str,
    *,
    min_buffer_size: int = 255,
    max_length: int = MAX_LONG_PACKET_LENGTH,
) -> None:
    """Emit USE_<PREFIX>_LONG_PACKET and <PREFIX>_LONG_PACKET_BUFFER_SIZE once per domain."""
    data = _get_data()
    if domain in data.long_packet_domains:
        return
    data.long_packet_domains.add(domain)
    cg.add_define(f"USE_{define_prefix}_LONG_PACKET")
    cg.add_define(
        f"{define_prefix}_LONG_PACKET_BUFFER_SIZE",
        max(
            min_buffer_size,
            *(
                long_packet_buffer_size(c[length_key], max_length)
                for c in CORE.config[domain]
                if is_long_fn(c)
            ),
        ),
    )


async def setup_payload_length(
    var: cg.MockObj,
    length: Any,
    *,
    lambda_setter: str = "set_payload_length_lambda",
    value_setter: str = "set_payload_length",
    arg_type: cg.MockObj = cg.ByteView,
) -> None:
    if cg.is_template(length):
        lambda_ = await cg.process_lambda(
            length,
            [(arg_type, "x")],
            return_type=cg.int32,
        )
        cg.add(getattr(var, lambda_setter)(lambda_))
    else:
        cg.add(getattr(var, value_setter)(length))


def _noise_floor_intervals(config: ConfigType) -> int:
    return (
        config[CONF_UPDATE_INTERVAL].total_milliseconds
        // config[CONF_SAMPLE_INTERVAL].total_milliseconds
    )


def _validate_noise_floor_buffer(config: ConfigType) -> ConfigType:
    if config[CONF_UPDATE_INTERVAL].total_milliseconds == SCHEDULER_DONT_RUN:
        raise cv.Invalid(
            f"'{CONF_UPDATE_INTERVAL}: never' is not supported; the noise floor is "
            "published at each update"
        )
    if _noise_floor_intervals(config) > MAX_NOISE_FLOOR_SAMPLES:
        raise cv.Invalid(
            f"At most {MAX_NOISE_FLOOR_SAMPLES} samples are taken in each update interval; "
            f"lengthen '{CONF_SAMPLE_INTERVAL}' or shorten '{CONF_UPDATE_INTERVAL}'"
        )
    return config


def noise_floor_sensor_schema(
    sensor_class: MockObjClass,
    parent_id_key: str,
    parent_class: MockObjClass,
) -> cv.Schema:
    return cv.All(
        cv.Schema(
            {
                cv.GenerateID(): cv.declare_id(sensor_class),
                cv.GenerateID(parent_id_key): cv.use_id(parent_class),
                # Sampled from loop(), so not more often than the main loop runs
                cv.Optional(CONF_SAMPLE_INTERVAL, default="100ms"): cv.All(
                    cv.positive_time_period_milliseconds,
                    cv.Range(min=cv.TimePeriod(milliseconds=20)),
                ),
                cv.Required(CONF_NOISE_FLOOR): sensor.sensor_schema(
                    unit_of_measurement=UNIT_DECIBEL_MILLIWATT,
                    accuracy_decimals=1,
                    device_class=DEVICE_CLASS_SIGNAL_STRENGTH,
                    state_class=STATE_CLASS_MEASUREMENT,
                    entity_category=ENTITY_CATEGORY_DIAGNOSTIC,
                ),
            }
        ).extend(cv.polling_component_schema("10s")),
        _validate_noise_floor_buffer,
    )


async def new_noise_floor_sensor(
    config: ConfigType,
    parent_id_key: str,
) -> cg.MockObj:
    var = cg.new_Pvariable(
        config[CONF_ID],
        await sensor.new_sensor(config[CONF_NOISE_FLOOR]),
        config[CONF_SAMPLE_INTERVAL].total_milliseconds,
    )
    await cg.register_component(var, config)
    await cg.register_parented(var, config[parent_id_key])
    count = min(MAX_NOISE_FLOOR_SAMPLES, _noise_floor_intervals(config) + 1)
    cg.add(var.set_sample_storage(cg.static_storage(config[CONF_ID], cg.int16, count)))
    return var


def register_radio_actions(
    domain: str,
    radio_class: MockObjClass,
    *,
    no_args_calls: tuple[tuple[str, str], ...] = (),
    send_packet_validator: Any = None,
    send_packet_stack: int | None = None,
    frequency_validator: Any = None,
    frequency_method: str = "retune",
    frequency_type: Any = cg.uint32,
) -> cv.Schema | None:
    """Register standard no-arg mode, send_packet, and set_frequency actions for a radio."""
    if no_args_calls:
        no_args_schema = automation.maybe_simple_id(
            {cv.GenerateID(): cv.use_id(radio_class)}
        )
        for name, call in no_args_calls:
            automation.register_apply_action(
                f"{domain}.{name}", no_args_schema, automation.ApplyCall(call)
            )

    send_schema = None
    if send_packet_validator is not None:
        send_schema = cv.maybe_simple_value(
            {
                cv.GenerateID(): cv.use_id(radio_class),
                cv.Required(CONF_DATA): cv.templatable(send_packet_validator),
            },
            key=CONF_DATA,
        )
        apply_bytes = (
            automation.ApplyBytes(CONF_DATA, "transmit_packet({})")
            if send_packet_stack is None
            else automation.ApplyBytes(
                CONF_DATA, "transmit_packet({})", stack=send_packet_stack
            )
        )
        automation.register_apply_action(
            f"{domain}.send_packet", send_schema, apply_bytes
        )

    if frequency_validator is not None:
        freq_schema = cv.maybe_simple_value(
            {
                cv.GenerateID(): cv.use_id(radio_class),
                cv.Required(CONF_FREQUENCY): cv.templatable(frequency_validator),
            },
            key=CONF_FREQUENCY,
        )
        automation.register_apply_action(
            f"{domain}.set_frequency",
            freq_schema,
            automation.ApplyField(CONF_FREQUENCY, frequency_method, frequency_type),
        )

    return send_schema
