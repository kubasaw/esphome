from esphome import automation, pins
import esphome.codegen as cg
from esphome.components import radio_common, spi
from esphome.components.const import (
    CONF_BANDWIDTH,
    CONF_BITRATE,
    CONF_BITSYNC,
    CONF_CODING_RATE,
    CONF_CRC_ENABLE,
    CONF_DEVIATION,
    CONF_DIO0_PIN,
    CONF_DIO1_PIN,
    CONF_MODULATION,
    CONF_ON_PACKET,
    CONF_PA_PIN,
    CONF_PA_POWER,
    CONF_PA_RAMP,
    CONF_PACKET_MODE,
    CONF_PAYLOAD_LENGTH,
    CONF_PREAMBLE_DETECT,
    CONF_PREAMBLE_SIZE,
    CONF_RST_PIN,
    CONF_RX_FLOOR,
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
from esphome.const import CONF_FREQUENCY
from esphome.types import ConfigType

DOMAIN = "sx127x"
MULTI_CONF = True
CODEOWNERS = ["@swoboda1337"]
DEPENDENCIES = ["spi"]

CONF_SX127X_ID = "sx127x_id"

CONF_AFC_BANDWIDTH = "afc_bandwidth"
CONF_AUTO_CAL = "auto_cal"
CONF_LNA_BOOST = "lna_boost"
CONF_PREAMBLE_ERRORS = "preamble_errors"
CONF_PREAMBLE_POLARITY = "preamble_polarity"

sx127x_ns = cg.esphome_ns.namespace("sx127x")
SX127x = sx127x_ns.class_("SX127x", cg.Component, spi.SPIDevice)
SX127xListener = sx127x_ns.class_("SX127xListener")
SX127xBw = sx127x_ns.enum("SX127xBw")
SX127xOpMode = sx127x_ns.enum("SX127xOpMode")
SX127xPaConfig = sx127x_ns.enum("SX127xPaConfig")
SX127xPaRamp = sx127x_ns.enum("SX127xPaRamp")
SX127xModemCfg1 = sx127x_ns.enum("SX127xModemCfg1")

FSK_OOK_BW = {
    "2_6kHz": SX127xBw.SX127X_BW_2_6,
    "3_1kHz": SX127xBw.SX127X_BW_3_1,
    "3_9kHz": SX127xBw.SX127X_BW_3_9,
    "5_2kHz": SX127xBw.SX127X_BW_5_2,
    "6_3kHz": SX127xBw.SX127X_BW_6_3,
    "7_8kHz": SX127xBw.SX127X_BW_7_8,
    "10_4kHz": SX127xBw.SX127X_BW_10_4,
    "12_5kHz": SX127xBw.SX127X_BW_12_5,
    "15_6kHz": SX127xBw.SX127X_BW_15_6,
    "20_8kHz": SX127xBw.SX127X_BW_20_8,
    "25_0kHz": SX127xBw.SX127X_BW_25_0,
    "31_3kHz": SX127xBw.SX127X_BW_31_3,
    "41_7kHz": SX127xBw.SX127X_BW_41_7,
    "50_0kHz": SX127xBw.SX127X_BW_50_0,
    "62_5kHz": SX127xBw.SX127X_BW_62_5,
    "83_3kHz": SX127xBw.SX127X_BW_83_3,
    "100_0kHz": SX127xBw.SX127X_BW_100_0,
    "125_0kHz": SX127xBw.SX127X_BW_125_0,
    "166_7kHz": SX127xBw.SX127X_BW_166_7,
    "200_0kHz": SX127xBw.SX127X_BW_200_0,
    "250_0kHz": SX127xBw.SX127X_BW_250_0,
}

LORA_BW = {
    "7_8kHz": SX127xBw.SX127X_BW_7_8,
    "10_4kHz": SX127xBw.SX127X_BW_10_4,
    "15_6kHz": SX127xBw.SX127X_BW_15_6,
    "20_8kHz": SX127xBw.SX127X_BW_20_8,
    "31_3kHz": SX127xBw.SX127X_BW_31_3,
    "41_7kHz": SX127xBw.SX127X_BW_41_7,
    "62_5kHz": SX127xBw.SX127X_BW_62_5,
    "125_0kHz": SX127xBw.SX127X_BW_125_0,
    "250_0kHz": SX127xBw.SX127X_BW_250_0,
    "500_0kHz": SX127xBw.SX127X_BW_500_0,
}

BW = {**FSK_OOK_BW, **LORA_BW}

CODING_RATE = {
    "CR_4_5": SX127xModemCfg1.CODING_RATE_4_5,
    "CR_4_6": SX127xModemCfg1.CODING_RATE_4_6,
    "CR_4_7": SX127xModemCfg1.CODING_RATE_4_7,
    "CR_4_8": SX127xModemCfg1.CODING_RATE_4_8,
}

MOD = SX127xOpMode.options("LORA", "FSK", "OOK", prefix="MOD_")

PA_PIN = SX127xPaConfig.options("RFO", "BOOST", prefix="PA_PIN_")

RAMP = {
    "10us": SX127xPaRamp.PA_RAMP_10,
    "12us": SX127xPaRamp.PA_RAMP_12,
    "15us": SX127xPaRamp.PA_RAMP_15,
    "20us": SX127xPaRamp.PA_RAMP_20,
    "25us": SX127xPaRamp.PA_RAMP_25,
    "31us": SX127xPaRamp.PA_RAMP_31,
    "40us": SX127xPaRamp.PA_RAMP_40,
    "50us": SX127xPaRamp.PA_RAMP_50,
    "62us": SX127xPaRamp.PA_RAMP_62,
    "100us": SX127xPaRamp.PA_RAMP_100,
    "125us": SX127xPaRamp.PA_RAMP_125,
    "250us": SX127xPaRamp.PA_RAMP_250,
    "500us": SX127xPaRamp.PA_RAMP_500,
    "1000us": SX127xPaRamp.PA_RAMP_1000,
    "2000us": SX127xPaRamp.PA_RAMP_2000,
    "3400us": SX127xPaRamp.PA_RAMP_3400,
}

SHAPING = {
    "CUTOFF_BR_X_2": SX127xPaRamp.CUTOFF_BR_X_2,
    "CUTOFF_BR_X_1": SX127xPaRamp.CUTOFF_BR_X_1,
    "GAUSSIAN_BT_0_3": SX127xPaRamp.GAUSSIAN_BT_0_3,
    "GAUSSIAN_BT_0_5": SX127xPaRamp.GAUSSIAN_BT_0_5,
    "GAUSSIAN_BT_1_0": SX127xPaRamp.GAUSSIAN_BT_1_0,
    "NONE": SX127xPaRamp.SHAPING_NONE,
}


MAX_PACKET_SIZE = 255
FIFO_SIZE = 64
# The radio's payload length register is 8 bits, and empty packets are rejected.
validate_packet_data = radio_common.validate_packet_data(MAX_PACKET_SIZE)


def is_long_packet(config: ConfigType) -> bool:
    """Whether config uses long packet RX (payload_length above FIFO_SIZE or lambda)."""
    if config.get(CONF_MODULATION) == "LORA" or not config.get(CONF_PACKET_MODE):
        return False
    return is_long_packet_length(config[CONF_PAYLOAD_LENGTH], FIFO_SIZE)


def long_packet_size(config: ConfigType) -> int:
    """The largest packet a long packet config receives."""
    return long_packet_buffer_size(config[CONF_PAYLOAD_LENGTH], MAX_LONG_PACKET_LENGTH)


HF_BAND_MIN_HZ = 525_000_000


def _validate_common(config: ConfigType) -> ConfigType:
    if config[CONF_PA_PIN] == "RFO" and config[CONF_PA_POWER] > 15:
        raise cv.Invalid(
            "PA power must be <= 15 dbm when using the RFO pin",
            path=[CONF_PA_POWER],
        )
    if config[CONF_PA_PIN] == "BOOST" and config[CONF_PA_POWER] < 2:
        raise cv.Invalid(
            "PA power must be >= 2 dbm when using the BOOST pin",
            path=[CONF_PA_POWER],
        )
    if config[CONF_LNA_BOOST] and config[CONF_FREQUENCY] < HF_BAND_MIN_HZ:
        raise cv.Invalid(
            "lna_boost is only available for HF band frequencies (>= 525 MHz)",
            path=[CONF_LNA_BOOST],
        )
    return config


def _validate_lora(config: ConfigType) -> ConfigType:
    if config[CONF_SPREADING_FACTOR] == 6 and config[CONF_PAYLOAD_LENGTH] == 0:
        raise cv.Invalid(
            "Payload length must be set when spreading factor is 6",
            path=[CONF_PAYLOAD_LENGTH],
        )
    return config


def _validate_fsk_ook(config: ConfigType) -> ConfigType:
    payload_length = config[CONF_PAYLOAD_LENGTH]
    payload_length_is_lambda = cg.is_template(payload_length)
    long_packet = is_long_packet(config)
    if config[CONF_PACKET_MODE] and not long_packet and CONF_DIO0_PIN not in config:
        raise cv.Invalid(
            "Config 'dio0_pin' required in packet mode",
            path=[CONF_DIO0_PIN],
        )
    if not config[CONF_PACKET_MODE] and (
        payload_length_is_lambda or payload_length > FIFO_SIZE
    ):
        raise cv.Invalid(
            f"packet_mode is required when payload_length > {FIFO_SIZE} or is a lambda",
            path=[CONF_PACKET_MODE],
        )
    if long_packet and CONF_DIO1_PIN not in config:
        raise cv.Invalid(
            f"dio1_pin is required when payload_length > {FIFO_SIZE} or is a lambda",
            path=[CONF_DIO1_PIN],
        )
    if long_packet and config[CONF_CRC_ENABLE]:
        raise cv.Invalid(
            f"crc_enable is not available with payload_length > {FIFO_SIZE}"
            " or a lambda",
            path=[CONF_CRC_ENABLE],
        )
    if not long_packet and CONF_DIO1_PIN in config:
        raise cv.Invalid(
            "dio1_pin is only used in packet mode with payload_length >"
            f" {FIFO_SIZE} or a lambda",
            path=[CONF_DIO1_PIN],
        )
    return config


validate_frequency = cv.All(cv.frequency, cv.int_range(min=int(137e6), max=int(1020e6)))


BASE_SCHEMA = (
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(SX127x),
            cv.Optional(CONF_AUTO_CAL, default=True): cv.boolean,
            cv.Optional(CONF_CRC_ENABLE, default=False): cv.boolean,
            cv.Required(CONF_FREQUENCY): validate_frequency,
            cv.Optional(CONF_LNA_BOOST, default=False): cv.boolean,
            cv.Optional(CONF_ON_PACKET): automation.validate_automation(single=True),
            cv.Optional(CONF_PA_PIN, default="BOOST"): cv.enum(PA_PIN),
            cv.Optional(CONF_PA_POWER, default=17): cv.int_range(min=0, max=17),
            cv.Optional(CONF_PA_RAMP, default="40us"): cv.enum(RAMP),
            cv.Required(CONF_RST_PIN): pins.internal_gpio_output_pin_schema,
            cv.Optional(CONF_RX_START, default=True): cv.boolean,
            cv.Optional(CONF_SYNC_VALUE, default=[]): cv.ensure_list(cv.hex_uint8_t),
        },
    )
    .extend(cv.COMPONENT_SCHEMA)
    .extend(spi.spi_device_schema(True, 8e6, "mode0"))
    .add_extra(_validate_common)
)

LORA_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_BANDWIDTH, default="125_0kHz"): cv.enum(LORA_BW),
        cv.Optional(CONF_CODING_RATE, default="CR_4_5"): cv.enum(CODING_RATE),
        cv.Required(CONF_DIO0_PIN): pins.internal_gpio_input_pin_schema,
        cv.Optional(CONF_PAYLOAD_LENGTH, default=0): cv.int_range(
            min=0, max=MAX_PACKET_SIZE
        ),
        cv.Optional(CONF_PREAMBLE_SIZE, default=8): cv.int_range(min=6, max=65535),
        cv.Optional(CONF_SPREADING_FACTOR, default=7): cv.int_range(min=6, max=12),
    }
).add_extra(_validate_lora)

OOK_SCHEMA = BASE_SCHEMA.extend(
    {
        cv.Optional(CONF_BANDWIDTH, default="125_0kHz"): cv.enum(FSK_OOK_BW),
        cv.Optional(CONF_BITRATE, default=4800): cv.int_range(min=500, max=300000),
        cv.Required(CONF_BITSYNC): cv.boolean,
        cv.Optional(CONF_DIO0_PIN): pins.internal_gpio_input_pin_schema,
        cv.Optional(CONF_DIO1_PIN): pins.internal_gpio_input_pin_schema,
        cv.Required(CONF_PACKET_MODE): cv.boolean,
        cv.Optional(CONF_PAYLOAD_LENGTH, default=0): cv.templatable(
            cv.int_range(min=0, max=MAX_LONG_PACKET_LENGTH)
        ),
        cv.Optional(CONF_PREAMBLE_DETECT, default=0): cv.int_range(min=0, max=3),
        cv.Optional(CONF_PREAMBLE_ERRORS, default=0): cv.int_range(min=0, max=31),
        cv.Optional(CONF_PREAMBLE_POLARITY, default=0xAA): cv.All(
            cv.hex_int, cv.one_of(0xAA, 0x55)
        ),
        cv.Optional(CONF_PREAMBLE_SIZE, default=0): cv.uint16_t,
        cv.Optional(CONF_RX_FLOOR, default=-94): cv.float_range(min=-128, max=-1),
        cv.Optional(CONF_SHAPING, default="NONE"): cv.enum(SHAPING),
    }
).add_extra(_validate_fsk_ook)

FSK_SCHEMA = OOK_SCHEMA.extend(
    {
        cv.Optional(CONF_AFC_BANDWIDTH): cv.enum(FSK_OOK_BW),
        cv.Optional(CONF_DEVIATION, default="5kHz"): cv.All(
            cv.frequency, cv.int_range(min=0, max=100000)
        ),
    }
)

CONFIG_SCHEMA = cv.typed_schema(
    {
        "LORA": LORA_SCHEMA,
        "FSK": FSK_SCHEMA,
        "OOK": OOK_SCHEMA,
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
    await cg.add_pin(var.set_dio0_pin, config.get(CONF_DIO0_PIN))
    await cg.add_pin(var.set_dio1_pin, config.get(CONF_DIO1_PIN))
    await cg.add_pin(var.set_rst_pin, config[CONF_RST_PIN])
    cg.add(var.set_auto_cal(config[CONF_AUTO_CAL]))
    cg.add(var.set_bandwidth(config[CONF_BANDWIDTH]))
    cg.add(var.set_frequency(config[CONF_FREQUENCY]))
    cg.add(var.set_lna_boost(config[CONF_LNA_BOOST]))
    cg.add(var.set_modulation(MOD[config[CONF_MODULATION]]))
    cg.add(var.set_pa_pin(config[CONF_PA_PIN]))
    cg.add(var.set_pa_ramp(config[CONF_PA_RAMP]))
    cg.add(var.set_pa_power(config[CONF_PA_POWER]))
    cg.add(var.set_crc_enable(config[CONF_CRC_ENABLE]))
    cg.add(var.set_preamble_size(config[CONF_PREAMBLE_SIZE]))
    cg.add(var.set_sync_value(config[CONF_SYNC_VALUE]))
    cg.add(var.set_rx_start(config[CONF_RX_START]))
    if config[CONF_MODULATION] == "LORA":
        cg.add(var.set_coding_rate(config[CONF_CODING_RATE]))
        cg.add(var.set_spreading_factor(config[CONF_SPREADING_FACTOR]))
        cg.add(var.set_payload_length(config[CONF_PAYLOAD_LENGTH]))
    else:
        cg.add(var.set_bitrate(config[CONF_BITRATE]))
        cg.add(var.set_bitsync(config[CONF_BITSYNC]))
        cg.add(var.set_packet_mode(config[CONF_PACKET_MODE]))
        cg.add(var.set_shaping(config[CONF_SHAPING]))
        cg.add(var.set_preamble_detect(config[CONF_PREAMBLE_DETECT]))
        cg.add(var.set_preamble_polarity(config[CONF_PREAMBLE_POLARITY]))
        cg.add(var.set_preamble_errors(config[CONF_PREAMBLE_ERRORS]))
        cg.add(var.set_rx_floor(config[CONF_RX_FLOOR]))
        if config[CONF_MODULATION] == "FSK":
            cg.add_optional(var.set_afc_bandwidth, config.get(CONF_AFC_BANDWIDTH))
            cg.add(var.set_deviation(config[CONF_DEVIATION]))
        if is_long_packet(config):
            add_long_packet_defines(
                DOMAIN,
                "SX127X",
                is_long_packet,
                CONF_PAYLOAD_LENGTH,
                min_buffer_size=MAX_PACKET_SIZE,
                max_length=MAX_LONG_PACKET_LENGTH,
            )
        await setup_payload_length(var, config[CONF_PAYLOAD_LENGTH])


SEND_PACKET_ACTION_SCHEMA = radio_common.register_radio_actions(
    DOMAIN,
    SX127x,
    no_args_calls=(
        ("run_image_cal", "run_image_cal()"),
        ("set_mode_tx", "set_mode_tx()"),
        ("set_mode_rx", "set_mode_rx()"),
        ("set_mode_sleep", "set_mode_sleep()"),
        ("set_mode_standby", "set_mode_standby()"),
    ),
    send_packet_validator=validate_packet_data,
    send_packet_stack=MAX_PACKET_SIZE,
    frequency_validator=validate_frequency,
)
