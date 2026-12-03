import logging
from typing import Any

from esphome import automation, pins
import esphome.codegen as cg
from esphome.components import spi
from esphome.components.const import (
    CONF_BANDWIDTH,
    CONF_BITRATE,
    CONF_CRC_ENABLE,
    CONF_DEVIATION,
    CONF_MODULATION,
    CONF_ON_PACKET,
    CONF_PA_POWER,
    CONF_PACKET_MODE,
    CONF_PAYLOAD_LENGTH,
    CONF_SYNC_VALUE,
)
from esphome.components.radio_common import (
    MAX_LONG_PACKET_LENGTH,
    add_long_packet_defines,
    is_long_packet_length,
    register_radio_actions,
    setup_payload_length,
    validate_raw_data,
)
import esphome.config_validation as cv
from esphome.const import (
    CONF_CHANNEL,
    CONF_FREQUENCY,
    CONF_OUTPUT_POWER,
    CONF_VALUE,
    CONF_WAIT_TIME,
)
from esphome.types import ConfigType

from . import registers
from .registers import compute_registers

_LOGGER = logging.getLogger(__name__)

CODEOWNERS = ["@lygris", "@gabest11"]
DEPENDENCIES = ["spi"]
DOMAIN = "cc1101"
MULTI_CONF = True

CONF_CC1101_ID = "cc1101_id"

ns = cg.esphome_ns.namespace("cc1101")
CC1101Component = ns.class_("CC1101Component", cg.Component, spi.SPIDevice)
CC1101Listener = ns.class_("CC1101Listener")
RX_FIFO_SIZE = 64

# Config keys
CONF_RX_ATTENUATION = "rx_attenuation"
CONF_DC_BLOCKING_FILTER = "dc_blocking_filter"
CONF_IF_FREQUENCY = "if_frequency"
CONF_FILTER_BANDWIDTH = "filter_bandwidth"
CONF_CHANNEL_SPACING = "channel_spacing"
CONF_FSK_DEVIATION = "fsk_deviation"
CONF_MSK_DEVIATION = "msk_deviation"
CONF_SYMBOL_RATE = "symbol_rate"
CONF_SYNC_MODE = "sync_mode"
CONF_CARRIER_SENSE_ABOVE_THRESHOLD = "carrier_sense_above_threshold"
CONF_MODULATION_TYPE = "modulation_type"
CONF_MANCHESTER = "manchester"
CONF_NUM_PREAMBLE = "num_preamble"
CONF_SYNC1 = "sync1"
CONF_SYNC0 = "sync0"
CONF_MAGN_TARGET = "magn_target"
CONF_MAX_LNA_GAIN = "max_lna_gain"
CONF_MAX_DVGA_GAIN = "max_dvga_gain"
CONF_CARRIER_SENSE_ABS_THR = "carrier_sense_abs_thr"
CONF_CARRIER_SENSE_REL_THR = "carrier_sense_rel_thr"
CONF_LNA_PRIORITY = "lna_priority"
CONF_FILTER_LENGTH_FSK_MSK = "filter_length_fsk_msk"
CONF_FILTER_LENGTH_ASK_OOK = "filter_length_ask_ook"
CONF_FREEZE = "freeze"
CONF_HYST_LEVEL = "hyst_level"
CONF_FOC_BS_CS_GATE = "foc_bs_cs_gate"
CONF_FOC_LIMIT = "foc_limit"
CONF_FOC_PRE_K = "foc_pre_k"
CONF_FOC_POST_K = "foc_post_k"
CONF_BS_LIMIT = "bs_limit"
CONF_BS_PRE_KI = "bs_pre_ki"
CONF_BS_PRE_KP = "bs_pre_kp"
CONF_BS_POST_KI = "bs_post_ki"
CONF_BS_POST_KP = "bs_post_kp"

# Packet mode config keys
CONF_PACKET_LENGTH = "packet_length"
CONF_WHITENING = "whitening"
CONF_WHITENING_ENABLE = "whitening_enable"
CONF_GDO0_PIN = "gdo0_pin"

# Enums (only those used by runtime cc1101.set_* actions need C++ enum bindings)
Modulation = ns.enum("Modulation", True)
MODULATION = Modulation.options(
    "2-FSK", "GFSK", "ASK/OOK", "4-FSK", "MSK", prefix="MODULATION_"
)

RxAttenuation = ns.enum("RxAttenuation", True)
RX_ATTENUATION = RxAttenuation.options(
    "0dB", "6dB", "12dB", "18dB", prefix="RX_ATTENUATION_"
)

_VALIDATE_FREQUENCY = cv.All(cv.frequency, cv.float_range(min=300.0e6, max=928.0e6))
_VALIDATE_PA_POWER = cv.float_range(min=-30.0, max=11.0)
_VALIDATE_BANDWIDTH = cv.All(cv.frequency, cv.float_range(min=58000, max=812000))
_VALIDATE_BITRATE = cv.float_range(min=600, max=500000)
_VALIDATE_DEVIATION = cv.All(cv.frequency, cv.float_range(min=1500, max=381000))
_VALIDATE_MSK_DEVIATION = cv.int_range(min=1, max=8)
_VALIDATE_IF_FREQUENCY = cv.All(cv.frequency, cv.float_range(min=25000, max=788000))
_VALIDATE_CHANNEL_SPACING = cv.All(cv.frequency, cv.float_range(min=25000, max=405000))


def _is_long_packet(payload_length: Any) -> bool:
    """A payload_length that does not fit the RX FIFO, or is a lambda."""
    return is_long_packet_length(payload_length, RX_FIFO_SIZE)


def _migrate_sync_bytes(config: ConfigType) -> ConfigType:
    if not isinstance(config, dict):
        return config
    has_sync1 = CONF_SYNC1 in config
    has_sync0 = CONF_SYNC0 in config
    if not (has_sync1 or has_sync0):
        return config
    if CONF_SYNC_VALUE in config:
        raise cv.Invalid(
            "Cannot specify 'sync_value' together with deprecated 'sync1'/'sync0'",
            path=[CONF_SYNC_VALUE],
        )
    _LOGGER.warning(
        "'sync1'/'sync0' in cc1101 are deprecated and will be removed in 2027.7.0; "
        "use 'sync_value: [sync1, sync0]' instead"
    )
    config = config.copy()
    sync1 = config.pop(CONF_SYNC1, 0xD3)
    sync0 = config.pop(CONF_SYNC0, 0x91)
    config[CONF_SYNC_VALUE] = [sync1, sync0]
    return config


def _validate_packet_mode(config: ConfigType) -> ConfigType:
    packet_mode = config.get(CONF_PACKET_MODE, False)
    payload_length = config.get(CONF_PAYLOAD_LENGTH, config.get(CONF_PACKET_LENGTH))
    if packet_mode:
        if CONF_GDO0_PIN not in config:
            raise cv.Invalid(
                "gdo0_pin is required when packet_mode is enabled",
                path=[CONF_GDO0_PIN],
            )
        if payload_length is None:
            raise cv.Invalid(
                "payload_length is required when packet_mode is enabled",
                path=[CONF_PAYLOAD_LENGTH],
            )
    elif cg.is_template(payload_length):
        raise cv.Invalid(
            "packet_mode is required when payload_length is a lambda",
            path=[CONF_PACKET_MODE],
        )
    if (
        packet_mode
        and _is_long_packet(payload_length)
        and config.get(CONF_CRC_ENABLE, False)
    ):
        raise cv.Invalid(
            "crc_enable is not supported with payload_length > 64 or a lambda",
            path=[CONF_CRC_ENABLE],
        )
    return config


BASE_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(CC1101Component),
            cv.Optional(CONF_GDO0_PIN): pins.internal_gpio_input_pin_schema,
            cv.Optional(CONF_PAYLOAD_LENGTH): cv.templatable(
                cv.int_range(min=0, max=MAX_LONG_PACKET_LENGTH)
            ),
            cv.Optional(CONF_ON_PACKET): automation.validate_automation(single=True),
            cv.Optional(CONF_PA_POWER, default=10): _VALIDATE_PA_POWER,
            cv.Optional(CONF_RX_ATTENUATION, default="0dB"): cv.enum(
                RX_ATTENUATION, upper=False
            ),
            cv.Optional(CONF_DC_BLOCKING_FILTER, default=True): cv.boolean,
            cv.Optional(CONF_FREQUENCY, default="433.92MHz"): _VALIDATE_FREQUENCY,
            cv.Optional(CONF_IF_FREQUENCY, default="153kHz"): _VALIDATE_IF_FREQUENCY,
            cv.Optional(CONF_BANDWIDTH, default="203kHz"): _VALIDATE_BANDWIDTH,
            cv.Optional(CONF_CHANNEL, default=0): cv.uint8_t,
            cv.Optional(
                CONF_CHANNEL_SPACING, default="200kHz"
            ): _VALIDATE_CHANNEL_SPACING,
            cv.Optional(CONF_BITRATE, default=5000): _VALIDATE_BITRATE,
            cv.Optional(CONF_SYNC_MODE, default="16/16"): cv.one_of(
                *registers.SYNC_MODE_VAL
            ),
            cv.Optional(CONF_CARRIER_SENSE_ABOVE_THRESHOLD, default=False): cv.boolean,
            cv.Optional(CONF_MANCHESTER, default=False): cv.boolean,
            cv.Optional(CONF_NUM_PREAMBLE, default=2): cv.int_range(min=0, max=7),
            cv.Optional(CONF_SYNC_VALUE, default=[0xD3, 0x91]): cv.All(
                cv.ensure_list(cv.hex_uint8_t), cv.Length(min=2, max=2)
            ),
            cv.Optional(CONF_MAGN_TARGET, default="42dB"): cv.one_of(
                *registers.MAGN_TARGET_VAL
            ),
            cv.Optional(CONF_MAX_LNA_GAIN, default="Default"): cv.one_of(
                *registers.MAX_LNA_GAIN_VAL
            ),
            cv.Optional(CONF_MAX_DVGA_GAIN, default="-3"): cv.one_of(
                *registers.MAX_DVGA_GAIN_VAL
            ),
            cv.Optional(CONF_CARRIER_SENSE_ABS_THR): cv.int_range(min=-8, max=7),
            cv.Optional(CONF_CARRIER_SENSE_REL_THR): cv.one_of(
                *registers.CS_REL_THR_VAL
            ),
            cv.Optional(CONF_LNA_PRIORITY, default=False): cv.boolean,
            cv.Optional(CONF_FREEZE): cv.one_of(*registers.FREEZE_VAL),
            cv.Optional(CONF_WAIT_TIME, default="32"): cv.one_of(
                *registers.WAIT_TIME_VAL
            ),
            cv.Optional(CONF_HYST_LEVEL): cv.one_of(*registers.HYST_LEVEL_VAL),
            cv.Optional(CONF_FOC_BS_CS_GATE): cv.boolean,
            cv.Optional(CONF_FOC_LIMIT): cv.one_of(*registers.FOC_LIMIT_VAL),
            cv.Optional(CONF_FOC_PRE_K): cv.one_of(*registers.FOC_PRE_K_VAL),
            cv.Optional(CONF_FOC_POST_K): cv.one_of(*registers.FOC_POST_K_VAL),
            cv.Optional(CONF_BS_LIMIT): cv.one_of(*registers.BS_LIMIT_VAL),
            cv.Optional(CONF_BS_PRE_KI): cv.one_of(*registers.BS_PRE_KI_VAL),
            cv.Optional(CONF_BS_PRE_KP): cv.one_of(*registers.BS_PRE_KP_VAL),
            cv.Optional(CONF_BS_POST_KI): cv.one_of(*registers.BS_POST_KI_VAL),
            cv.Optional(CONF_BS_POST_KP): cv.one_of(*registers.BS_POST_KP_VAL),
            cv.Optional(CONF_PACKET_MODE, default=False): cv.boolean,
            cv.Optional(CONF_CRC_ENABLE, default=False): cv.boolean,
            cv.Optional(CONF_WHITENING_ENABLE, default=False): cv.boolean,
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
    .extend(spi.spi_device_schema(cs_pin_required=True))
    .add_extra(_validate_packet_mode)
)

FSK_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_DEVIATION): _VALIDATE_DEVIATION,
        cv.Optional(CONF_FILTER_LENGTH_FSK_MSK): cv.one_of(
            *registers.FILTER_FSK_MSK_VAL
        ),
    }
)

MSK_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_MSK_DEVIATION): _VALIDATE_MSK_DEVIATION,
        cv.Optional(CONF_FILTER_LENGTH_FSK_MSK): cv.one_of(
            *registers.FILTER_FSK_MSK_VAL
        ),
    }
)

ASK_OOK_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_FILTER_LENGTH_ASK_OOK): cv.one_of(
            *registers.FILTER_ASK_OOK_VAL
        ),
    }
)

CONFIG_SCHEMA = cv.All(
    cv.rename_key(
        CONF_MODULATION_TYPE, CONF_MODULATION, removed_in="2027.7.0", component=DOMAIN
    ),
    cv.rename_key(
        CONF_SYMBOL_RATE, CONF_BITRATE, removed_in="2027.7.0", component=DOMAIN
    ),
    cv.rename_key(
        CONF_FILTER_BANDWIDTH, CONF_BANDWIDTH, removed_in="2027.7.0", component=DOMAIN
    ),
    cv.rename_key(
        CONF_FSK_DEVIATION, CONF_DEVIATION, removed_in="2027.7.0", component=DOMAIN
    ),
    cv.rename_key(
        CONF_PACKET_LENGTH, CONF_PAYLOAD_LENGTH, removed_in="2027.7.0", component=DOMAIN
    ),
    cv.rename_key(
        CONF_OUTPUT_POWER, CONF_PA_POWER, removed_in="2027.7.0", component=DOMAIN
    ),
    cv.rename_key(
        CONF_WHITENING, CONF_WHITENING_ENABLE, removed_in="2027.7.0", component=DOMAIN
    ),
    _migrate_sync_bytes,
    cv.typed_schema(
        {
            "2-FSK": FSK_SCHEMA,
            "GFSK": FSK_SCHEMA,
            "4-FSK": FSK_SCHEMA,
            "ASK/OOK": ASK_OOK_SCHEMA,
            "MSK": MSK_SCHEMA,
        },
        key=CONF_MODULATION,
        default_type="ASK/OOK",
        upper=False,
    ),
)


async def to_code(config):
    var = await spi.new_spi_component(config)

    regs, pa_byte, effective_power = compute_registers(config)
    reg_table = cg.shared_progmem_array("cc1101_regs", cg.uint8, regs)
    cg.add(
        var.set_initial_config(
            reg_table, pa_byte, config[CONF_PA_POWER], effective_power
        )
    )
    if config[CONF_PACKET_MODE]:
        cg.add(var.set_packet_mode(True))

    await cg.add_pin(var.set_gdo0_pin, config.get(CONF_GDO0_PIN))
    if (payload_length := config.get(CONF_PAYLOAD_LENGTH)) is not None:
        # packet_mode can also be switched on at run time, so this does not check it
        if _is_long_packet(payload_length):
            add_long_packet_defines(
                DOMAIN,
                "CC1101",
                lambda c: _is_long_packet(c.get(CONF_PAYLOAD_LENGTH)),
                CONF_PAYLOAD_LENGTH,
                min_buffer_size=RX_FIFO_SIZE,
                max_length=MAX_LONG_PACKET_LENGTH,
            )
        await setup_payload_length(var, payload_length)
    if CONF_ON_PACKET in config:
        await automation.build_automation(
            var.get_packet_trigger(),
            [
                (cg.ByteView, "x"),
                (cg.float_, "freq_offset"),
                (cg.float_, "rssi"),
                (cg.uint8, "lqi"),
            ],
            config[CONF_ON_PACKET],
        )


SEND_PACKET_ACTION_SCHEMA = register_radio_actions(
    "cc1101",
    CC1101Component,
    no_args_calls=(
        ("set_mode_tx", "set_mode_tx()"),
        ("set_mode_rx", "set_mode_rx()"),
        ("set_mode_standby", "set_mode_standby()"),
        ("set_mode_sleep", "set_mode_sleep()"),
        ("begin_tx", "begin_tx()"),
        ("begin_rx", "begin_rx()"),
        ("reset", "reset()"),
        ("set_idle", "set_idle()"),
        ("power_down", "power_down()"),
        ("wake_up", "wake_up()"),
    ),
    # TX FIFO size
    send_packet_validator=cv.All(validate_raw_data, cv.Length(max=64)),
)


_SETTER_ACTIONS = (
    (CONF_FREQUENCY, _VALIDATE_FREQUENCY, cg.float_, "set_frequency"),
    (CONF_PA_POWER, _VALIDATE_PA_POWER, cg.float_, "set_pa_power"),
    (CONF_OUTPUT_POWER, _VALIDATE_PA_POWER, cg.float_, "set_output_power"),
    (
        CONF_MODULATION,
        cv.enum(MODULATION, upper=False),
        Modulation,
        "set_modulation",
    ),
    (
        CONF_MODULATION_TYPE,
        cv.enum(MODULATION, upper=False),
        Modulation,
        "set_modulation_type",
    ),
    (CONF_BITRATE, _VALIDATE_BITRATE, cg.float_, "set_bitrate"),
    (CONF_SYMBOL_RATE, _VALIDATE_BITRATE, cg.float_, "set_symbol_rate"),
    (
        CONF_RX_ATTENUATION,
        cv.enum(RX_ATTENUATION, upper=False),
        RxAttenuation,
        "set_rx_attenuation",
    ),
    (CONF_DC_BLOCKING_FILTER, cv.boolean, cg.bool_, "set_dc_blocking_filter"),
    (CONF_MANCHESTER, cv.boolean, cg.bool_, "set_manchester"),
    (CONF_BANDWIDTH, _VALIDATE_BANDWIDTH, cg.float_, "set_bandwidth"),
    (CONF_FILTER_BANDWIDTH, _VALIDATE_BANDWIDTH, cg.float_, "set_filter_bandwidth"),
    (CONF_DEVIATION, _VALIDATE_DEVIATION, cg.float_, "set_deviation"),
    (CONF_FSK_DEVIATION, _VALIDATE_DEVIATION, cg.float_, "set_fsk_deviation"),
    (CONF_MSK_DEVIATION, _VALIDATE_MSK_DEVIATION, cg.uint8, "set_msk_deviation"),
    (CONF_CHANNEL, cv.uint8_t, cg.uint8, "set_channel"),
    (
        CONF_CHANNEL_SPACING,
        _VALIDATE_CHANNEL_SPACING,
        cg.float_,
        "set_channel_spacing",
    ),
    (CONF_IF_FREQUENCY, _VALIDATE_IF_FREQUENCY, cg.float_, "set_if_frequency"),
)


def _register_setter_actions() -> None:
    for action_key, validator, value_type, method in _SETTER_ACTIONS:
        automation.register_apply_action(
            f"cc1101.set_{action_key}",
            cv.maybe_simple_value(
                {
                    cv.GenerateID(): cv.use_id(CC1101Component),
                    cv.Required(CONF_VALUE): cv.templatable(validator),
                },
                key=CONF_VALUE,
            ),
            automation.ApplyField(CONF_VALUE, method, value_type),
        )


_register_setter_actions()
