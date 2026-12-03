from typing import Any

from esphome import automation, pins
from esphome.automation import maybe_simple_id
import esphome.codegen as cg
from esphome.components import spi
from esphome.components.const import CONF_CRC_ENABLE, CONF_ON_PACKET, CONF_PACKET_MODE
from esphome.components.radio_common import (
    MAX_LONG_PACKET_LENGTH,
    add_long_packet_defines,
    is_long_packet_length,
    setup_payload_length,
    validate_raw_data,
)
import esphome.config_validation as cv
from esphome.const import (
    CONF_CHANNEL,
    CONF_DATA,
    CONF_FREQUENCY,
    CONF_ID,
    CONF_OUTPUT_POWER,
    CONF_VALUE,
    CONF_WAIT_TIME,
)
from esphome.types import ConfigType

from . import registers
from .registers import compute_registers

CODEOWNERS = ["@lygris", "@gabest11"]
DEPENDENCIES = ["spi"]
DOMAIN = "cc1101"
MULTI_CONF = True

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

# Optional settings to generate setter calls for
CONFIG_MAP = {
    cv.Optional(CONF_OUTPUT_POWER, default=10): cv.float_range(min=-30.0, max=11.0),
    cv.Optional(CONF_RX_ATTENUATION, default="0dB"): cv.enum(
        RX_ATTENUATION, upper=False
    ),
    cv.Optional(CONF_DC_BLOCKING_FILTER, default=True): cv.boolean,
    cv.Optional(CONF_FREQUENCY, default="433.92MHz"): cv.All(
        cv.frequency, cv.float_range(min=300.0e6, max=928.0e6)
    ),
    cv.Optional(CONF_IF_FREQUENCY, default="153kHz"): cv.All(
        cv.frequency, cv.float_range(min=25000, max=788000)
    ),
    cv.Optional(CONF_FILTER_BANDWIDTH, default="203kHz"): cv.All(
        cv.frequency, cv.float_range(min=58000, max=812000)
    ),
    cv.Optional(CONF_CHANNEL, default=0): cv.uint8_t,
    cv.Optional(CONF_CHANNEL_SPACING, default="200kHz"): cv.All(
        cv.frequency, cv.float_range(min=25000, max=405000)
    ),
    cv.Optional(CONF_FSK_DEVIATION): cv.All(
        cv.frequency, cv.float_range(min=1500, max=381000)
    ),
    cv.Optional(CONF_MSK_DEVIATION): cv.int_range(min=1, max=8),
    cv.Optional(CONF_SYMBOL_RATE, default=5000): cv.float_range(min=600, max=500000),
    cv.Optional(CONF_SYNC_MODE, default="16/16"): cv.one_of(*registers.SYNC_MODE_VAL),
    cv.Optional(CONF_CARRIER_SENSE_ABOVE_THRESHOLD, default=False): cv.boolean,
    cv.Optional(CONF_MODULATION_TYPE, default="ASK/OOK"): cv.enum(
        MODULATION, upper=False
    ),
    cv.Optional(CONF_MANCHESTER, default=False): cv.boolean,
    cv.Optional(CONF_NUM_PREAMBLE, default=2): cv.int_range(min=0, max=7),
    cv.Optional(CONF_SYNC1, default=0xD3): cv.hex_uint8_t,
    cv.Optional(CONF_SYNC0, default=0x91): cv.hex_uint8_t,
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
    cv.Optional(CONF_CARRIER_SENSE_REL_THR): cv.one_of(*registers.CS_REL_THR_VAL),
    cv.Optional(CONF_LNA_PRIORITY, default=False): cv.boolean,
    cv.Optional(CONF_FILTER_LENGTH_FSK_MSK): cv.one_of(*registers.FILTER_FSK_MSK_VAL),
    cv.Optional(CONF_FILTER_LENGTH_ASK_OOK): cv.one_of(*registers.FILTER_ASK_OOK_VAL),
    cv.Optional(CONF_FREEZE): cv.one_of(*registers.FREEZE_VAL),
    cv.Optional(CONF_WAIT_TIME, default="32"): cv.one_of(*registers.WAIT_TIME_VAL),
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
    cv.Optional(CONF_WHITENING, default=False): cv.boolean,
}


def _is_long_packet(packet_length: Any) -> bool:
    """A packet_length that does not fit the RX FIFO, or is a lambda."""
    return is_long_packet_length(packet_length, RX_FIFO_SIZE)


def _validate_packet_mode(config: ConfigType) -> ConfigType:
    packet_mode = config.get(CONF_PACKET_MODE, False)
    packet_length = config.get(CONF_PACKET_LENGTH)
    if packet_mode:
        if CONF_GDO0_PIN not in config:
            raise cv.Invalid("gdo0_pin is required when packet_mode is enabled")
        if packet_length is None:
            raise cv.Invalid("packet_length is required when packet_mode is enabled")
    elif cg.is_template(packet_length):
        raise cv.Invalid("packet_mode is required when packet_length is a lambda")
    if (
        packet_mode
        and _is_long_packet(packet_length)
        and config.get(CONF_CRC_ENABLE, False)
    ):
        raise cv.Invalid(
            "crc_enable is not supported with packet_length > 64 or a lambda"
        )
    return config


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(CC1101Component),
            cv.Optional(CONF_GDO0_PIN): pins.internal_gpio_input_pin_schema,
            cv.Optional(CONF_PACKET_LENGTH): cv.templatable(
                cv.int_range(min=0, max=MAX_LONG_PACKET_LENGTH)
            ),
            cv.Optional(CONF_ON_PACKET): automation.validate_automation(single=True),
        }
    )
    .extend(CONFIG_MAP)
    .extend(cv.COMPONENT_SCHEMA)
    .extend(spi.spi_device_schema(cs_pin_required=True)),
    _validate_packet_mode,
)


async def to_code(config):
    var = await spi.new_spi_component(config)

    regs, pa_byte, effective_power = compute_registers(config)
    reg_table = cg.shared_progmem_array("cc1101_regs", cg.uint8, regs)
    cg.add(
        var.set_initial_config(
            reg_table, pa_byte, config[CONF_OUTPUT_POWER], effective_power
        )
    )
    if config[CONF_PACKET_MODE]:
        cg.add(var.set_packet_mode(True))

    await cg.add_pin(var.set_gdo0_pin, config.get(CONF_GDO0_PIN))
    if (packet_length := config.get(CONF_PACKET_LENGTH)) is not None:
        # packet_mode can also be switched on at run time, so this does not check it
        if _is_long_packet(packet_length):
            add_long_packet_defines(
                DOMAIN,
                "CC1101",
                lambda c: _is_long_packet(c.get(CONF_PACKET_LENGTH)),
                CONF_PACKET_LENGTH,
                min_buffer_size=RX_FIFO_SIZE,
                max_length=MAX_LONG_PACKET_LENGTH,
            )
        await setup_payload_length(
            var,
            packet_length,
            lambda_setter="set_packet_length_lambda",
            value_setter="set_packet_length",
        )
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


CC1101_ACTION_SCHEMA = cv.Schema(
    maybe_simple_id({cv.GenerateID(CONF_ID): cv.use_id(CC1101Component)})
)


for _name, _call in (
    ("cc1101.begin_tx", "begin_tx()"),
    ("cc1101.begin_rx", "begin_rx()"),
    ("cc1101.reset", "reset()"),
    ("cc1101.set_idle", "set_idle()"),
    ("cc1101.power_down", "power_down()"),
    ("cc1101.wake_up", "wake_up()"),
):
    automation.register_apply_action(
        _name, CC1101_ACTION_SCHEMA, automation.ApplyCall(_call)
    )


SEND_PACKET_ACTION_SCHEMA = cv.maybe_simple_value(
    {
        cv.GenerateID(): cv.use_id(CC1101Component),
        # TX FIFO size
        cv.Required(CONF_DATA): cv.templatable(
            cv.All(validate_raw_data, cv.Length(max=64))
        ),
    },
    key=CONF_DATA,
)


automation.register_apply_action(
    "cc1101.send_packet",
    SEND_PACKET_ACTION_SCHEMA,
    automation.ApplyBytes(CONF_DATA, "transmit_packet({})"),
)


_CONFIG_VALIDATORS = {opt.schema: validator for opt, validator in CONFIG_MAP.items()}

# Each key has a set_<key> action validated exactly like the config option.
_SETTER_ACTIONS = (
    (CONF_FREQUENCY, cg.float_),
    (CONF_OUTPUT_POWER, cg.float_),
    (CONF_MODULATION_TYPE, Modulation),
    (CONF_SYMBOL_RATE, cg.float_),
    (CONF_RX_ATTENUATION, RxAttenuation),
    (CONF_DC_BLOCKING_FILTER, cg.bool_),
    (CONF_MANCHESTER, cg.bool_),
    (CONF_FILTER_BANDWIDTH, cg.float_),
    (CONF_FSK_DEVIATION, cg.float_),
    (CONF_MSK_DEVIATION, cg.uint8),
    (CONF_CHANNEL, cg.uint8),
    (CONF_CHANNEL_SPACING, cg.float_),
    (CONF_IF_FREQUENCY, cg.float_),
)


def _register_setter_actions() -> None:
    for conf_key, value_type in _SETTER_ACTIONS:
        automation.register_apply_action(
            f"cc1101.set_{conf_key}",
            cv.maybe_simple_value(
                {
                    cv.GenerateID(): cv.use_id(CC1101Component),
                    cv.Required(CONF_VALUE): cv.templatable(
                        _CONFIG_VALIDATORS[conf_key]
                    ),
                },
                key=CONF_VALUE,
            ),
            automation.ApplyField(CONF_VALUE, f"set_{conf_key}", value_type),
        )


_register_setter_actions()
