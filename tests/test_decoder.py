import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "receiver"))
from decoder import decode  # noqa: E402


def make_packet():
    p = bytearray(15)
    p[0] = 0x24          # start
    p[1] = 0x5A          # device 5, id high nibble A
    p[2] = 0xBF          # id low nibble B; flags 0xF: low batt + bit8 of avg/gust/dir
    p[3] = 0x10          # avg wind low byte
    p[4] = 0x20          # gust low byte
    p[5] = 0x0E          # dir low byte -> 256 + 14 = 270
    p[6], p[7] = 0x01, 0xFC   # rain 508 -> 2.0 in
    p[8], p[9] = 0x22, 0xBC   # light hi bits 2; temp 0x2BC = 700 -> 30.0
    p[10] = 55           # humidity
    p[11], p[12] = 0x12, 0x34
    p[13] = 7            # uv
    p[14] = 0x99         # check
    return bytes(p)


def test_decode_fields():
    r = decode(make_packet())
    assert r.start == 0x24
    assert r.device == 5
    assert r.station_id == 0xAB
    assert r.low_battery is True
    assert r.wind_avg_mph == pytest.approx((256 + 0x10) * 0.2237, abs=0.01)
    assert r.wind_gust_mph == pytest.approx((256 + 0x20) * 0.2237, abs=0.01)
    assert r.wind_direction_deg == 270
    assert r.rain_in == 2.0
    assert r.temperature == 30.0
    assert r.humidity == 55
    assert r.light == (2 << 16) | 0x1234
    assert r.uv == 7
    assert r.check == 0x99
    assert r.raw_hex == make_packet().hex()


def test_flags_are_independent():
    p = bytearray(make_packet())
    p[2] = 0xB8  # low battery only
    r = decode(bytes(p))
    assert r.low_battery is True
    assert r.wind_avg_mph == pytest.approx(0x10 * 0.2237, abs=0.01)
    assert r.wind_direction_deg == 0x0E


def test_wrong_length():
    with pytest.raises(ValueError):
        decode(b"\x00" * 14)
