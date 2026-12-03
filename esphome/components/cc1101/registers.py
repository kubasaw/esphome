"""Compile-time register and PA table calculation for CC1101."""

from __future__ import annotations

import math
from typing import Any

XTAL_FREQUENCY = 26_000_000.0
NUM_CONFIG_REGISTERS = 0x2F  # 0x00 (IOCFG2) .. 0x2E (TEST0)

# Datasheet defaults matching CC1101Component's initial register state (0x00..0x2E)
DEFAULT_REGS: bytes = bytes.fromhex(
    "0D2E0D07D391FF047600000F001EC4EC"
    "8C220222F847073014366C034091876B"
    "F85610A90A200D4100597F3F88310B"
)

# CC1101 Design Note DN013 PA tables: flat pairs of (register_value, dbm_diff_x10)
_PA_TABLES: tuple[tuple[int, int, bytes], ...] = (
    (
        300_000_000,
        348_000_000,
        bytes.fromhex(
            "C00EC30AC60BC90A810C850D880BCF0B"
            "8D0B500A400A3D0A550A390B2B0F2910"
            "280A270B260C250D330B1F0B1D0C320B"
            "1A0A1813170B0C0B0A0F0812070B060D"
            "050D0413"
        ),
    ),
    (
        378_000_000,
        464_000_000,
        bytes.fromhex(
            "C015C30BC60AC90ACC0A850A880C8B0D"
            "8E13400C3C0D3A0A8F0F370A360C280A"
            "2615250F24131E0A1C0C1A0F1812170A"
            "0C0C150F0812070A060C050E0410"
        ),
    ),
    (
        779_000_000,
        899_999_999,
        bytes.fromhex(
            "C00DC30BC60BC90ACC0ACE0A840B870A"
            "CF0A8C0D500E400C3F0B550A570C8F0C"
            "2A0E28102614250F24121D0E1B0D1910"
            "220A0D0F0B0C090F210A1311050C120C"
        ),
    ),
    (
        900_000_000,
        928_000_000,
        bytes.fromhex(
            "C01AC30BC60BC90ACD0C840B870A8A0B"
            "8D0D8E0B510A3E0B3B0B390D2B0D360F"
            "350E2610250E24121D0E1B0D190F180A"
            "170A0C0B0A0D08101313050B120D030C"
        ),
    ),
)

SYNC_MODE_VAL = {"None": 0, "15/16": 1, "16/16": 2, "30/32": 3}
_MODULATION_VAL = {"2-FSK": 0, "GFSK": 1, "ASK/OOK": 3, "4-FSK": 4, "MSK": 7}
_RX_ATTENUATION_VAL = {"0dB": 0, "6dB": 1, "12dB": 2, "18dB": 3}
MAGN_TARGET_VAL = {
    k: i
    for i, k in enumerate(
        ("24dB", "27dB", "30dB", "33dB", "36dB", "38dB", "40dB", "42dB")
    )
}
MAX_LNA_GAIN_VAL = {
    k: i
    for i, k in enumerate(
        ("Default", "2.6dB", "6.1dB", "7.4dB", "9.2dB", "11.5dB", "14.6dB", "17.1dB")
    )
}
MAX_DVGA_GAIN_VAL = {"Default": 0, "-1": 1, "-2": 2, "-3": 3}
CS_REL_THR_VAL = {"Default": 0, "+6dB": 1, "+10dB": 2, "+14dB": 3}
FILTER_FSK_MSK_VAL = {"8": 0, "16": 1, "32": 2, "64": 3}
FILTER_ASK_OOK_VAL = {"4dB": 0, "8dB": 1, "12dB": 2, "16dB": 3}
FREEZE_VAL = {"Default": 0, "On Sync": 1, "Analog Only": 2, "Analog And Digital": 3}
WAIT_TIME_VAL = {"8": 0, "16": 1, "24": 2, "32": 3}
HYST_LEVEL_VAL = {"None": 0, "Low": 1, "Medium": 2, "High": 3}
FOC_LIMIT_VAL = {"Disabled": 0, "BW/8": 1, "BW/4": 2, "BW/2": 3}
FOC_PRE_K_VAL = {"K": 0, "2K": 1, "3K": 2, "4K": 3}
FOC_POST_K_VAL = {"Same": 0, "K/2": 1}
BS_LIMIT_VAL = {"Disabled": 0, "3.125%": 1, "6.25%": 2, "12.5%": 3}
BS_PRE_KI_VAL = {"KI": 0, "2KI": 1, "3KI": 2, "4KI": 3}
BS_PRE_KP_VAL = {"KP": 0, "2KP": 1, "3KP": 2, "4KP": 3}
BS_POST_KI_VAL = {"Same": 0, "KI/2": 1}
BS_POST_KP_VAL = {"Same": 0, "KP": 1}

# (config_key, reg_addr, bit_shift, bit_width, mapping_or_None)
_BITFIELDS: tuple[tuple[str, int, int, int, dict[str, int] | None], ...] = (
    ("rx_attenuation", 0x03, 4, 2, _RX_ATTENUATION_VAL),
    ("sync1", 0x04, 0, 8, None),
    ("sync0", 0x05, 0, 8, None),
    ("crc_enable", 0x08, 2, 1, None),
    ("whitening", 0x08, 6, 1, None),
    ("whitening_enable", 0x08, 6, 1, None),
    ("channel", 0x0A, 0, 8, None),
    ("sync_mode", 0x12, 0, 2, SYNC_MODE_VAL),
    ("carrier_sense_above_threshold", 0x12, 2, 1, None),
    ("manchester", 0x12, 3, 1, None),
    ("num_preamble", 0x13, 4, 3, None),
    ("foc_limit", 0x19, 0, 2, FOC_LIMIT_VAL),
    ("foc_post_k", 0x19, 2, 1, FOC_POST_K_VAL),
    ("foc_pre_k", 0x19, 3, 2, FOC_PRE_K_VAL),
    ("foc_bs_cs_gate", 0x19, 5, 1, None),
    ("bs_limit", 0x1A, 0, 2, BS_LIMIT_VAL),
    ("bs_post_kp", 0x1A, 2, 1, BS_POST_KP_VAL),
    ("bs_post_ki", 0x1A, 3, 1, BS_POST_KI_VAL),
    ("bs_pre_kp", 0x1A, 4, 2, BS_PRE_KP_VAL),
    ("bs_pre_ki", 0x1A, 6, 2, BS_PRE_KI_VAL),
    ("magn_target", 0x1B, 0, 3, MAGN_TARGET_VAL),
    ("max_lna_gain", 0x1B, 3, 3, MAX_LNA_GAIN_VAL),
    ("max_dvga_gain", 0x1B, 6, 2, MAX_DVGA_GAIN_VAL),
    ("carrier_sense_abs_thr", 0x1C, 0, 4, None),
    ("carrier_sense_rel_thr", 0x1C, 4, 2, CS_REL_THR_VAL),
    ("lna_priority", 0x1C, 6, 1, None),
    ("filter_length_fsk_msk", 0x1D, 0, 2, FILTER_FSK_MSK_VAL),
    ("filter_length_ask_ook", 0x1D, 0, 2, FILTER_ASK_OOK_VAL),
    ("freeze", 0x1D, 2, 2, FREEZE_VAL),
    ("wait_time", 0x1D, 4, 2, WAIT_TIME_VAL),
    ("hyst_level", 0x1D, 6, 2, HYST_LEVEL_VAL),
)


def _set_bits(reg: int, shift: int, width: int, value: int) -> int:
    mask = ((1 << width) - 1) << shift
    return (reg & ~mask) | ((int(value) << shift) & mask)


def split_float(value: float, mbits: int) -> tuple[int, int]:
    """Decompose value into (exponent, mantissa) matching the CC1101 register format."""
    m_tmp, e_tmp = math.frexp(value)
    if e_tmp <= mbits:
        return 0, 0
    e = e_tmp - mbits - 1
    m = int(((m_tmp * 2.0 - 1.0) * (1 << (mbits + 1))) + 1.0) >> 1
    if m == (1 << mbits):
        e += 1
        m = 0
    return e & 0xFF, m


def compute_pa_setting(freq_reg: int, dbm_target: float) -> tuple[int, float]:
    """Compute PA register byte and effective output power for a 24-bit FREQ register."""
    freq_hz = int(freq_reg * XTAL_FREQUENCY / (1 << 16))
    for lo, hi, table in _PA_TABLES:
        if lo <= freq_hz <= hi:
            dbmi = 120
            scaled = dbm_target * 10.0
            target = (
                int(math.floor(scaled + 0.5))
                if scaled >= 0
                else int(math.ceil(scaled - 0.5))
            )
            for i in range(0, len(table), 2):
                val, diff = table[i], table[i + 1]
                dbmi -= diff
                if target >= dbmi and not (0x61 <= val <= 0x6F):
                    return val, dbmi / 10.0
            return 0x03, -30.0
    return 0xC0, dbm_target


def compute_registers(config: dict[str, Any]) -> tuple[list[int], int, float]:
    """Compute initial 47-byte register table, PA byte, and effective output power."""
    regs = list(DEFAULT_REGS)

    for key, addr, shift, width, mapping in _BITFIELDS:
        if (val := config.get(key)) is not None:
            regs[addr] = _set_bits(
                regs[addr], shift, width, mapping[val] if mapping else val
            )

    if (sync := config.get("sync_value")) is not None:
        regs[0x04], regs[0x05] = sync[0] & 0xFF, sync[1] & 0xFF
    if (val := config.get("dc_blocking_filter")) is not None:
        regs[0x12] = _set_bits(regs[0x12], 7, 1, 0 if val else 1)
    if (val := config.get("if_frequency")) is not None:
        regs[0x0B] = _set_bits(regs[0x0B], 0, 5, int(val * (1 << 10) / XTAL_FREQUENCY))
    if (val := config.get("frequency")) is not None:
        freq = int(val * (1 << 16) / XTAL_FREQUENCY)
        regs[0x0D], regs[0x0E], regs[0x0F] = (
            (freq >> 16) & 0xFF,
            (freq >> 8) & 0xFF,
            freq & 0xFF,
        )
    if (val := config.get("bandwidth", config.get("filter_bandwidth"))) is not None:
        e, m = split_float(XTAL_FREQUENCY / (val * 8.0), 2)
        regs[0x10] = _set_bits(_set_bits(regs[0x10], 6, 2, e), 4, 2, m)
    modulation = config.get("modulation", config.get("modulation_type"))
    if modulation is not None:
        mod = _MODULATION_VAL[modulation]
        regs[0x12] = _set_bits(regs[0x12], 4, 3, mod)
        regs[0x22] = _set_bits(regs[0x22], 0, 3, 1 if mod == 3 else 0)
    if (val := config.get("bitrate")) is not None:
        rate = val / 2.0 if modulation == "4-FSK" else val
        e, m = split_float(rate * (1 << 28) / XTAL_FREQUENCY, 8)
        regs[0x10], regs[0x11] = _set_bits(regs[0x10], 0, 4, e), m & 0xFF
    elif (val := config.get("symbol_rate")) is not None:
        e, m = split_float(val * (1 << 28) / XTAL_FREQUENCY, 8)
        regs[0x10], regs[0x11] = _set_bits(regs[0x10], 0, 4, e), m & 0xFF
    if (val := config.get("channel_spacing")) is not None:
        e, m = split_float(val * (1 << 18) / XTAL_FREQUENCY, 8)
        regs[0x13], regs[0x14] = _set_bits(regs[0x13], 0, 2, e), m & 0xFF
    if (val := config.get("deviation", config.get("fsk_deviation"))) is not None:
        e, m = split_float(val * (1 << 17) / XTAL_FREQUENCY, 3)
        regs[0x15] = _set_bits(_set_bits(regs[0x15], 4, 3, e), 0, 3, m)
    if (val := config.get("msk_deviation")) is not None:
        regs[0x15] = _set_bits(_set_bits(regs[0x15], 4, 3, 0), 0, 3, val - 1)

    freq_reg = (regs[0x0D] << 16) | (regs[0x0E] << 8) | regs[0x0F]
    pa_byte, effective_power = compute_pa_setting(
        freq_reg, config.get("pa_power", config.get("output_power", 10.0))
    )
    return regs, pa_byte, effective_power
