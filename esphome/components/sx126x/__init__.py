from esphome import automation, pins
import esphome.codegen as cg
from esphome.components import radio_common, spi
from esphome.components.const import (
    CONF_BANDWIDTH,
    CONF_BITRATE,
    CONF_CODING_RATE,
    CONF_CRC_ENABLE,
    CONF_DEVIATION,
    CONF_DIO1_PIN,
    CONF_MODULATION,
    CONF_ON_PACKET,
    CONF_PA_POWER,
    CONF_PA_RAMP,
    CONF_PAYLOAD_LENGTH,
    CONF_PREAMBLE_DETECT,
    CONF_PREAMBLE_SIZE,
    CONF_RST_PIN,
    CONF_RX_START,
    CONF_SHAPING,
    CONF_SPREADING_FACTOR,
    CONF_SYNC_VALUE,
)
from esphome.components.radio_common import (
    MAX_LONG_PACKET_LENGTH,
    add_long_packet_defines,
    is_long_packet_length,
    long_packet_buffer_size,
    setup_payload_length,
)
import esphome.config_validation as cv
from esphome.const import CONF_BUSY_PIN, CONF_FREQUENCY
from esphome.core import TimePeriod
from esphome.types import ConfigType

DOMAIN = "sx126x"
MULTI_CONF = True
CODEOWNERS = ["@swoboda1337"]
DEPENDENCIES = ["spi"]

CONF_SX126X_ID = "sx126x_id"

CONF_COLD = "cold"
CONF_CRC_INVERTED = "crc_inverted"
CONF_CRC_SIZE = "crc_size"
CONF_CRC_POLYNOMIAL = "crc_polynomial"
CONF_CRC_INITIAL = "crc_initial"
CONF_HW_VERSION = "hw_version"
CONF_RF_SWITCH = "rf_switch"
CONF_RX_BOOST = "rx_boost"
CONF_TCXO_VOLTAGE = "tcxo_voltage"
CONF_TCXO_DELAY = "tcxo_delay"
CONF_USE_DCDC = "use_dcdc"
CONF_WHITENING_ENABLE = "whitening_enable"
CONF_WHITENING_INITIAL = "whitening_initial"

sx126x_ns = cg.esphome_ns.namespace("sx126x")
SX126x = sx126x_ns.class_("SX126x", cg.Component)
SX126xListener = sx126x_ns.class_("SX126xListener")
SX126xBw = sx126x_ns.enum("SX126xBw")
SX126xPacketType = sx126x_ns.enum("SX126xPacketType")
SX126xTcxoCtrl = sx126x_ns.enum("SX126xTcxoCtrl")
SX126xRampTime = sx126x_ns.enum("SX126xRampTime")
SX126xPulseShape = sx126x_ns.enum("SX126xPulseShape")
SX126xLoraCr = sx126x_ns.enum("SX126xLoraCr")

FSK_BW = {
    "4_8kHz": SX126xBw.SX126X_BW_4800,
    "5_8kHz": SX126xBw.SX126X_BW_5800,
    "7_3kHz": SX126xBw.SX126X_BW_7300,
    "9_7kHz": SX126xBw.SX126X_BW_9700,
    "11_7kHz": SX126xBw.SX126X_BW_11700,
    "14_6kHz": SX126xBw.SX126X_BW_14600,
    "19_5kHz": SX126xBw.SX126X_BW_19500,
    "23_4kHz": SX126xBw.SX126X_BW_23400,
    "29_3kHz": SX126xBw.SX126X_BW_29300,
    "39_0kHz": SX126xBw.SX126X_BW_39000,
    "46_9kHz": SX126xBw.SX126X_BW_46900,
    "58_6kHz": SX126xBw.SX126X_BW_58600,
    "78_2kHz": SX126xBw.SX126X_BW_78200,
    "93_8kHz": SX126xBw.SX126X_BW_93800,
    "117_3kHz": SX126xBw.SX126X_BW_117300,
    "156_2kHz": SX126xBw.SX126X_BW_156200,
    "187_2kHz": SX126xBw.SX126X_BW_187200,
    "234_3kHz": SX126xBw.SX126X_BW_234300,
    "312_0kHz": SX126xBw.SX126X_BW_312000,
    "373_6kHz": SX126xBw.SX126X_BW_373600,
    "467_0kHz": SX126xBw.SX126X_BW_467000,
}

LORA_BW = {
    "7_8kHz": SX126xBw.SX126X_BW_7810,
    "10_4kHz": SX126xBw.SX126X_BW_10420,
    "15_6kHz": SX126xBw.SX126X_BW_15630,
    "20_8kHz": SX126xBw.SX126X_BW_20830,
    "31_3kHz": SX126xBw.SX126X_BW_31250,
    "41_7kHz": SX126xBw.SX126X_BW_41670,
    "62_5kHz": SX126xBw.SX126X_BW_62500,
    "125_0kHz": SX126xBw.SX126X_BW_125000,
    "250_0kHz": SX126xBw.SX126X_BW_250000,
    "500_0kHz": SX126xBw.SX126X_BW_500000,
}

BW = {**FSK_BW, **LORA_BW}

CODING_RATE = SX126xLoraCr.options(
    "CR_4_5", "CR_4_6", "CR_4_7", "CR_4_8", prefix="LORA_"
)

MOD = {
    "LORA": SX126xPacketType.PACKET_TYPE_LORA,
    "FSK": SX126xPacketType.PACKET_TYPE_GFSK,
}

TCXO_VOLTAGE = SX126xTcxoCtrl.options(
    "1_6V",
    "1_7V",
    "1_8V",
    "2_2V",
    "2_4V",
    "2_7V",
    "3_0V",
    "3_3V",
    "NONE",
    prefix="TCXO_CTRL_",
)

RAMP = {
    "10us": SX126xRampTime.PA_RAMP_10,
    "20us": SX126xRampTime.PA_RAMP_20,
    "40us": SX126xRampTime.PA_RAMP_40,
    "80us": SX126xRampTime.PA_RAMP_80,
    "200us": SX126xRampTime.PA_RAMP_200,
    "800us": SX126xRampTime.PA_RAMP_800,
    "1700us": SX126xRampTime.PA_RAMP_1700,
    "3400us": SX126xRampTime.PA_RAMP_3400,
}

SHAPING = {
    "GAUSSIAN_BT_0_3": SX126xPulseShape.GAUSSIAN_BT_0_3,
    "GAUSSIAN_BT_0_5": SX126xPulseShape.GAUSSIAN_BT_0_5,
    "GAUSSIAN_BT_0_7": SX126xPulseShape.GAUSSIAN_BT_0_7,
    "GAUSSIAN_BT_1_0": SX126xPulseShape.GAUSSIAN_BT_1_0,
    "NONE": SX126xPulseShape.NO_FILTER,
}


MAX_PACKET_SIZE = 255
# The radio sends packets of 1 to MAX_PACKET_SIZE bytes.
validate_packet_data = radio_common.validate_packet_data(MAX_PACKET_SIZE)


def is_long_packet(config: ConfigType) -> bool:
    """Whether config uses long packet RX (payload_length above 255 or lambda)."""
    if config.get(CONF_MODULATION) == "LORA":
        return False
    return is_long_packet_length(config[CONF_PAYLOAD_LENGTH], MAX_PACKET_SIZE)


def long_packet_size(config: ConfigType) -> int:
    """The largest packet a long packet config receives."""
    return long_packet_buffer_size(config[CONF_PAYLOAD_LENGTH], MAX_LONG_PACKET_LENGTH)


def _validate_lora(config: ConfigType) -> ConfigType:
    if config[CONF_SPREADING_FACTOR] == 6 and config[CONF_PAYLOAD_LENGTH] == 0:
        raise cv.Invalid(
            "Payload length must be set when spreading factor is 6",
            path=[CONF_PAYLOAD_LENGTH],
        )
    return config


def _validate_fsk(config: ConfigType) -> ConfigType:
    if config[CONF_PREAMBLE_DETECT] > len(config[CONF_SYNC_VALUE]):
        raise cv.Invalid(
            "Preamble detection length must be <= sync value length",
            path=[CONF_PREAMBLE_DETECT],
        )
    if is_long_packet(config) and config[CONF_CRC_ENABLE]:
        raise cv.Invalid(
            f"crc_enable is not available with payload_length > {MAX_PACKET_SIZE}"
            " or a lambda",
            path=[CONF_CRC_ENABLE],
        )
    return config


validate_frequency = cv.All(cv.frequency, cv.int_range(min=int(137e6), max=int(1020e6)))


BASE_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(SX126x),
            cv.Required(CONF_BUSY_PIN): pins.gpio_input_pin_schema,
            cv.Optional(CONF_CRC_ENABLE, default=False): cv.boolean,
            cv.Required(CONF_DIO1_PIN): pins.gpio_input_pin_schema,
            cv.Required(CONF_FREQUENCY): validate_frequency,
            cv.Required(CONF_HW_VERSION): cv.one_of(
                "sx1261", "sx1262", "sx1268", "llcc68", lower=True
            ),
            cv.Optional(CONF_ON_PACKET): automation.validate_automation(single=True),
            cv.Optional(CONF_PA_POWER, default=17): cv.int_range(min=-3, max=22),
            cv.Optional(CONF_PA_RAMP, default="40us"): cv.enum(RAMP),
            cv.Required(CONF_RST_PIN): pins.gpio_output_pin_schema,
            cv.Optional(CONF_RX_BOOST, default=False): cv.boolean,
            cv.Optional(CONF_RX_START, default=True): cv.boolean,
            cv.Required(CONF_RF_SWITCH): cv.boolean,
            cv.Optional(CONF_SYNC_VALUE, default=[]): cv.All(
                cv.ensure_list(cv.hex_uint8_t), cv.Length(max=8)
            ),
            cv.Optional(CONF_TCXO_VOLTAGE, default="NONE"): cv.enum(TCXO_VOLTAGE),
            cv.Optional(CONF_TCXO_DELAY, default="5ms"): cv.All(
                cv.positive_time_period_microseconds,
                cv.Range(max=TimePeriod(microseconds=262144000)),
            ),
            cv.Optional(CONF_USE_DCDC, default=False): cv.boolean,
        },
    )
    .extend(cv.COMPONENT_SCHEMA)
    .extend(spi.spi_device_schema(True, 8e6, "mode0"))
)

LORA_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_BANDWIDTH, default="125_0kHz"): cv.enum(LORA_BW),
        cv.Optional(CONF_CODING_RATE, default="CR_4_5"): cv.enum(CODING_RATE),
        cv.Optional(CONF_PAYLOAD_LENGTH, default=0): cv.int_range(
            min=0, max=MAX_PACKET_SIZE
        ),
        cv.Optional(CONF_PREAMBLE_SIZE, default=8): cv.int_range(min=6, max=65535),
        cv.Optional(CONF_SPREADING_FACTOR, default=7): cv.int_range(min=6, max=12),
    }
).add_extra(_validate_lora)

FSK_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_BANDWIDTH, default="156_2kHz"): cv.enum(FSK_BW),
        cv.Optional(CONF_BITRATE, default=4800): cv.int_range(min=600, max=300000),
        cv.Optional(CONF_CRC_INVERTED, default=True): cv.boolean,
        cv.Optional(CONF_CRC_SIZE, default=2): cv.int_range(min=1, max=2),
        cv.Optional(CONF_CRC_POLYNOMIAL, default=0x1021): cv.All(
            cv.hex_int, cv.Range(min=0, max=0xFFFF)
        ),
        cv.Optional(CONF_CRC_INITIAL, default=0x1D0F): cv.All(
            cv.hex_int, cv.Range(min=0, max=0xFFFF)
        ),
        cv.Optional(CONF_DEVIATION, default="5kHz"): cv.All(
            cv.frequency, cv.int_range(min=0, max=100000)
        ),
        cv.Optional(CONF_PAYLOAD_LENGTH, default=0): cv.templatable(
            cv.int_range(min=0, max=MAX_LONG_PACKET_LENGTH)
        ),
        cv.Optional(CONF_PREAMBLE_DETECT, default=2): cv.int_range(min=0, max=4),
        cv.Optional(CONF_PREAMBLE_SIZE, default=8): cv.int_range(min=1, max=65535),
        cv.Optional(CONF_SHAPING, default="NONE"): cv.enum(SHAPING),
        cv.Optional(CONF_WHITENING_ENABLE, default=False): cv.boolean,
        cv.Optional(CONF_WHITENING_INITIAL, default=0x0100): cv.All(
            cv.hex_int, cv.Range(min=0, max=0x1FF)
        ),
    }
).add_extra(_validate_fsk)

CONFIG_SCHEMA = cv.typed_schema(
    {
        "LORA": LORA_SCHEMA,
        "FSK": FSK_SCHEMA,
    },
    key=CONF_MODULATION,
    upper=True,
)


async def to_code(config: ConfigType) -> None:
    var = await spi.new_spi_component(config)
    if CONF_ON_PACKET in config:
        await automation.build_automation(
            var.get_packet_trigger(),
            [
                (cg.ByteView, "x"),
                (cg.float_, "rssi"),
                (cg.float_, "snr"),
            ],
            config[CONF_ON_PACKET],
        )
    await cg.add_pin(var.set_dio1_pin, config.get(CONF_DIO1_PIN))
    await cg.add_pin(var.set_rst_pin, config[CONF_RST_PIN])
    await cg.add_pin(var.set_busy_pin, config[CONF_BUSY_PIN])
    cg.add(var.set_bandwidth(config[CONF_BANDWIDTH]))
    cg.add(var.set_frequency(config[CONF_FREQUENCY]))
    if config[CONF_HW_VERSION] == "sx1261":
        cg.add(var.set_sx1261(True))
    cg.add(var.set_modulation(MOD[config[CONF_MODULATION]]))
    cg.add(var.set_pa_ramp(config[CONF_PA_RAMP]))
    cg.add(var.set_pa_power(config[CONF_PA_POWER]))
    cg.add(var.set_crc_enable(config[CONF_CRC_ENABLE]))
    cg.add(var.set_preamble_size(config[CONF_PREAMBLE_SIZE]))
    cg.add(var.set_sync_value(config[CONF_SYNC_VALUE]))
    cg.add(var.set_rx_boost(config[CONF_RX_BOOST]))
    cg.add(var.set_rx_start(config[CONF_RX_START]))
    cg.add(var.set_rf_switch(config[CONF_RF_SWITCH]))
    cg.add(var.set_tcxo_voltage(config[CONF_TCXO_VOLTAGE]))
    cg.add(var.set_tcxo_delay(config[CONF_TCXO_DELAY]))
    cg.add(var.set_use_dcdc(config[CONF_USE_DCDC]))
    if config[CONF_MODULATION] == "LORA":
        cg.add(var.set_coding_rate(config[CONF_CODING_RATE]))
        cg.add(var.set_spreading_factor(config[CONF_SPREADING_FACTOR]))
        cg.add(var.set_payload_length(config[CONF_PAYLOAD_LENGTH]))
    else:
        cg.add(var.set_bitrate(config[CONF_BITRATE]))
        cg.add(var.set_deviation(config[CONF_DEVIATION]))
        cg.add(var.set_shaping(config[CONF_SHAPING]))
        cg.add(var.set_preamble_detect(config[CONF_PREAMBLE_DETECT]))
        cg.add(var.set_crc_inverted(config[CONF_CRC_INVERTED]))
        cg.add(var.set_crc_size(config[CONF_CRC_SIZE]))
        cg.add(var.set_crc_polynomial(config[CONF_CRC_POLYNOMIAL]))
        cg.add(var.set_crc_initial(config[CONF_CRC_INITIAL]))
        cg.add(var.set_whitening_enable(config[CONF_WHITENING_ENABLE]))
        cg.add(var.set_whitening_initial(config[CONF_WHITENING_INITIAL]))
        if is_long_packet(config):
            add_long_packet_defines(
                DOMAIN,
                "SX126X",
                is_long_packet,
                CONF_PAYLOAD_LENGTH,
                min_buffer_size=MAX_PACKET_SIZE,
                max_length=MAX_LONG_PACKET_LENGTH,
            )
        await setup_payload_length(var, config[CONF_PAYLOAD_LENGTH])


SEND_PACKET_ACTION_SCHEMA = radio_common.register_radio_actions(
    DOMAIN,
    SX126x,
    no_args_calls=(
        ("run_image_cal", "run_image_cal()"),
        ("set_mode_tx", "set_mode_tx()"),
        ("set_mode_rx", "set_mode_rx()"),
        ("set_mode_standby", "set_mode_standby(sx126x::STDBY_XOSC)"),
    ),
    send_packet_validator=validate_packet_data,
    send_packet_stack=MAX_PACKET_SIZE,
    frequency_validator=validate_frequency,
)

SET_MODE_SLEEP_ACTION_SCHEMA = automation.maybe_simple_id(
    {
        cv.GenerateID(): cv.use_id(SX126x),
        cv.Optional(CONF_COLD, default=False): cv.templatable(cv.boolean),
    }
)

automation.register_apply_action(
    "sx126x.set_mode_sleep",
    SET_MODE_SLEEP_ACTION_SCHEMA,
    automation.ApplyField(CONF_COLD, "set_mode_sleep", cg.bool_),
)
