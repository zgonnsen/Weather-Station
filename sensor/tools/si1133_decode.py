#!/usr/bin/env python3
"""Decode Si1133 I2C traffic sniffed between the Rainman FT020T MCU and its Si1133.

The Rainman configures the Si1133 with the same parameter set as the Silicon Labs
reference driver (Thunderboard Sense BSP / Linux iio si1133), so the reference
lux and UV-index polynomials apply.

Usage:
  python3 si1133_decode.py "0x00 0xFF 0xFF 0xAF 0x00 0x03 0x23 0x00 0x01 0xAF 0x00 0x03 0x3F"
"""
import sys

# ---------- configuration decode ----------
PARAMS = {0x01: "CHAN_LIST", 0x2A: "MEASRATE_H", 0x2B: "BURST"}
for ch in range(6):
    b = 2 + 4 * ch
    PARAMS[b] = f"ADCCONFIG{ch}"; PARAMS[b+1] = f"ADCSENS{ch}"
    PARAMS[b+2] = f"ADCPOST{ch}"; PARAMS[b+3] = f"MEASCONFIG{ch}"
ADCMUX = {0: "Small IR", 1: "Medium IR", 2: "Large IR", 11: "White",
          13: "Large White", 24: "UV", 25: "UV-Deep"}
DECIM = {0: 1024, 1: 2048, 2: 4096, 3: 512}
DECIM_T0 = {0: 48.8, 1: 97.6, 2: 195.0, 3: 24.4}   # us at HW_GAIN = 0


def decode_param(addr, val):
    name = PARAMS.get(addr, f"param 0x{addr:02X}")
    if name == "CHAN_LIST":
        return f"{name} = 0x{val:02X}: channels {[i for i in range(6) if val >> i & 1]} enabled"
    if name.startswith("ADCCONFIG"):
        d, m = (val >> 5) & 3, val & 0x1F
        return (f"{name} = 0x{val:02X}: photodiode {ADCMUX.get(m, m)} (ADCMUX {m}), "
                f"decimation {DECIM[d]} clocks")
    if name.startswith("ADCSENS"):
        hsig, sw, hw = val >> 7, (val >> 4) & 7, val & 0xF
        return (f"{name} = 0x{val:02X}: HSIG={hsig} ({'high range, sens /14.5' if hsig else 'normal range'}), "
                f"SW_GAIN={sw} ({1 << sw} samples summed), HW_GAIN={hw} (integration x{1 << hw})")
    if name.startswith("ADCPOST"):
        return (f"{name} = 0x{val:02X}: {'24-bit signed' if val >> 6 & 1 else '16-bit unsigned'} output, "
                f"POSTSHIFT={(val >> 3) & 7} (result >> {(val >> 3) & 7}), threshold sel {val & 3}")
    if name.startswith("MEASCONFIG"):
        return f"{name} = 0x{val:02X}: counter index {val >> 6}"
    return f"{name} = 0x{val:02X}"


def decode_write(reg, data):
    """reg = first byte after the I2C address (register pointer), data = following bytes."""
    if reg == 0x0A and len(data) == 2:          # INPUT0 + COMMAND in one transaction
        val, cmd = data
        if cmd & 0xC0 == 0x80:
            return "PARAM_SET " + decode_param(cmd & 0x3F, val)
    if reg == 0x0B:
        return {0x00: "RESET_CMD_CTR", 0x01: "RESET_SW", 0x11: "FORCE",
                0x12: "PAUSE", 0x13: "START"}.get(data[0], f"COMMAND 0x{data[0]:02X}")
    if reg == 0x0F:
        return f"IRQ_ENABLE = 0x{data[0]:02X}"
    return f"write reg 0x{reg:02X} <- {' '.join(f'{b:02X}' for b in data)}"


# ---------- reference conversion (Silicon Labs si1133 driver) ----------
LUX_HIGH = [(0, 209), (1665, 93), (2064, 65), (-2671, 234)]
LUX_LOW = [(0, 0), (1921, 29053), (-1022, 36363), (2320, 20789), (-367, 57909),
           (-1774, 38240), (-608, 46775), (-1503, 51831), (-1886, 58928)]
UV_K = [(1281, 30902), (-638, 46301)]
ADC_THRESHOLD = 16000


def _i32(v):  # wrap to signed 32-bit, like the C driver running in the station MCU
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >> 31 else v


def _cdiv(a, b):  # C integer division (truncate toward zero)
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def _inner(v, frac, mag, shift):
    t = _cdiv(_i32(v << frac), mag)
    if shift >= 0:
        return _i32(t << shift)
    return t >> -shift  # arithmetic shift, as on the station's ARM MCU


def _poly(x, y, in_frac, out_frac, coeffs):
    """Silicon Labs si1133 polynomial, evaluated with 32-bit integer overflow."""
    out = 0
    for info, mag in coeffs:
        u = info & 0xFFFF
        xo, yo = (u & 0x70) >> 4, u & 0x07
        sign = -1 if u & 0x80 else 1
        hi = (u >> 8) & 0xFF
        shift = hi - 256 if hi & 0x80 else hi
        if xo == 0 and yo == 0:
            out = _i32(out + _i32(sign * mag << out_frac))
            continue
        x1 = _inner(x, in_frac, mag, shift) if xo > 0 else 1
        x2 = _inner(x, in_frac, mag, shift) if xo > 1 else 1
        y1 = _inner(y, in_frac, mag, shift) if yo > 0 else 1
        y2 = _inner(y, in_frac, mag, shift) if yo > 1 else 1
        out = _i32(out + sign * _i32(_i32(_i32(x1 * x2) * y1) * y2))
    return abs(out)


def uv_index(ch0):
    return _poly(0, ch0, 15, 12, UV_K) / 4096.0


def lux(vis_high, vis_low, ir):
    if vis_high > ADC_THRESHOLD or ir > ADC_THRESHOLD:
        return _poly(vis_high, ir, 7, 12, LUX_HIGH) / 4096.0
    return _poly(vis_low, ir, 15, 12, LUX_LOW) / 4096.0


def s24(b):
    v = b[0] << 16 | b[1] << 8 | b[2]
    return v - (1 << 24) if v & 0x800000 else v


def decode_read(buf):
    """buf = 13 bytes read starting at IRQ_STATUS (0x12): IRQ_STATUS, HOSTOUT0..HOSTOUT11."""
    irq = buf[0]
    ch = [s24(buf[1 + 3 * i: 4 + 3 * i]) for i in range(4)]
    return {"irq_status": irq, "ch0_uv": ch[0], "ch1_white_hi": ch[1], "ch2_ir": ch[2],
            "ch3_white_lo": ch[3], "uv_index": uv_index(ch[0]), "lux": lux(ch[1], ch[3], ch[2])}


def encode_read(target_lux, target_uvi, irq_status=0x0F):
    """Build 13 bytes (IRQ_STATUS + HOSTOUT0..11) the station will turn into roughly
    target_lux and target_uvi. IR is held at 0. Low range (ch3) covers up to ~5000 lux,
    high range (ch1 > 16000) is used above that. UV is searched on the rising side of the
    UV curve, which peaks near UVI 9 (ch0 about 2168)."""
    uv = min(range(0, 2169), key=lambda c: abs(uv_index(c) - target_uvi))
    if target_lux <= 5000:
        hi, lo = 0, min(range(0, 61441), key=lambda c: abs(lux(0, c, 0) - target_lux))
    else:
        lo = 0
        hi = min(range(16001, 400000, 7), key=lambda c: abs(lux(c, 0, 0) - target_lux))
    out = [irq_status]
    for v in (uv, hi, 0, lo):
        out += [(v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF]
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        b = [int(t, 16) for t in arg.replace(",", " ").split()]
        print(decode_read(b))
