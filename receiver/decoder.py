"""Decode a 15-byte Rainman (FT020T) LoRa weather packet.

Field layout and conversions follow rainmanweather.py, which is known to work
with the station. This module has no hardware dependencies, so it can be
tested on any machine.

Byte layout (nibbles are high nibble first):
    0       start byte
    1 hi    device type
    1 lo,2 hi  station id
    2 lo    flags: bit3 low battery, bit2/1/0 = bit 8 of avg wind / gust / direction
    3       avg wind, low 8 bits (0.1 m/s)
    4       gust wind, low 8 bits (0.1 m/s)
    5       wind direction, low 8 bits (degrees)
    6-7     rainfall (0.1 mm, cumulative)
    8 hi    bits 1-0 = light bits 17-16
    8 lo,9  temperature, 12 bits, (raw - 400) / 10
    10      humidity (%)
    11-12   light, low 16 bits
    13      UV
    14      check byte (not validated yet)

Light and UV come from the station's Si1133 light sensor, which is now the Pico
in sensor/. The Pico sends one value per packet and uses the UV byte as a tag
for what the light field holds (see sensor/src/frames.h). decode_frame() turns
the pair back into a named value.
"""

from dataclasses import asdict, dataclass
from typing import Optional

PACKET_LENGTH = 15
MS_TO_MPH = 2.237


@dataclass
class Reading:
    raw_hex: str
    start: int
    device: int
    station_id: int
    low_battery: bool
    wind_avg_mph: float
    wind_gust_mph: float
    wind_direction_deg: int
    rain_in: float
    temperature: float
    humidity: int
    light: int
    uv: int
    check: int
    frame: Optional[str] = None
    frame_value: Optional[float] = None

    def to_dict(self):
        return asdict(self)


def decode(packet: bytes) -> Reading:
    """Decode one packet. Raises ValueError if the length is wrong."""
    if len(packet) != PACKET_LENGTH:
        raise ValueError(f"expected {PACKET_LENGTH} bytes, got {len(packet)}")
    p = packet
    flags = p[2] & 0x0F
    wind_avg_raw = ((flags >> 2) & 1) << 8 | p[3]
    wind_gust_raw = ((flags >> 1) & 1) << 8 | p[4]
    return Reading(
        raw_hex=bytes(p).hex(),
        start=p[0],
        device=p[1] >> 4,
        station_id=((p[1] & 0x0F) << 4) | (p[2] >> 4),
        low_battery=bool(flags >> 3),
        wind_avg_mph=round(wind_avg_raw * 0.1 * MS_TO_MPH, 2),
        wind_gust_mph=round(wind_gust_raw * 0.1 * MS_TO_MPH, 2),
        wind_direction_deg=(flags & 1) << 8 | p[5],
        rain_in=round(((p[6] << 8) | p[7]) / 254, 3),
        temperature=(((p[8] & 0x0F) << 8 | p[9]) - 400) / 10,
        humidity=p[10],
        light=((p[8] >> 4) & 0x03) << 16 | (p[11] << 8) | p[12],
        uv=p[13],
        check=p[14],
        **_frame_fields(((p[8] >> 4) & 0x03) << 16 | (p[11] << 8) | p[12], p[13]),
    )


# Pico frames: UV byte tag -> name. Keep in sync with sensor/src/frames.h.
FRAME_TAGS = {30: "lux", 50: "uv_index", 70: "water_temp_c", 90: "water_distance_mm"}
FRAME_TAG_TOLERANCE = 4
FRAME_NO_DATA = 70000


def decode_frame(light, uv):
    """Return (name, value) for a Pico frame, or None if the UV byte is not a tag.

    value is None when the Pico reported the sensor missing or failing.
    """
    tag = min(FRAME_TAGS, key=lambda t: abs(t - uv))
    if abs(tag - uv) > FRAME_TAG_TOLERANCE:
        return None
    name = FRAME_TAGS[tag]
    if light >= FRAME_NO_DATA:
        return name, None
    if name == "lux":
        value = light if light <= 20000 else 20000 + (light - 20000) * 4
    elif name == "uv_index":
        value = round(light / 100, 2)
    elif name == "water_temp_c":
        value = round(light / 100 - 10, 2)
    else:
        value = light
    return name, value


def _frame_fields(light, uv):
    frame = decode_frame(light, uv)
    if frame is None:
        return {}
    return {"frame": frame[0], "frame_value": frame[1]}
