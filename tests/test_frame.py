# =============================================================================
# SYNWAVE - tests/test_frame.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from synwave_core import frame  # noqa: E402
from synwave_core.errors import ErrorCode  # noqa: E402

CASES = json.loads((ROOT / "schemas" / "catalog" / "frame-cases.json").read_text(encoding="utf-8"))["cases"]


class FrameTest(unittest.TestCase):
    def refused(self, result, data):
        with self.assertRaises(frame.FrameError) as caught:
            frame.decode(data)
        self.assertEqual(caught.exception.result, result)
        return caught.exception

    def test_crc32c_of_rfc_3720(self):
        self.assertEqual(frame.crc32c(b"123456789"), 0xE3069283)
        self.assertEqual(frame.crc32c(bytes(32)), 0x8A9136AA)
        self.assertEqual(frame.crc32c(b"\xff" * 32), 0x62A8AB43)

    def test_every_case(self):
        self.assertEqual(len(CASES), 29)
        for case in CASES:
            with self.subTest(case["id"]):
                data = bytes.fromhex(case["frame"])
                if case["result"] != "OK":
                    self.assertEqual(self.refused(case["result"], data).answerable, case["answerable"])
                    continue
                read = frame.decode(data)
                for key in ("message", "sequence", "transaction_id", "boot_id", "config_generation", "flags"):
                    self.assertEqual(read[key], case[key], key)
                again = frame.pack_raw(read["message_type"], read["payload"], minor=read["minor"],
                                       **{k: read[k] for k in ("sequence", "transaction_id", "boot_id",
                                                               "config_generation", "flags")})
                self.assertEqual(again, data)

    def test_every_single_bit_error_is_dropped(self):
        data = frame.encode(3, bytes(16), sequence=9)
        for bit in range(len(data) * 8):
            broken = bytearray(data)
            broken[bit // 8] ^= 1 << (bit % 8)
            self.assertFalse(self.refused("BAD_MAGIC" if bit < 32 else "BAD_CRC", bytes(broken)).answerable)

    def test_limits(self):
        biggest = frame.load_frame()["max_payload_bytes"]
        self.assertEqual(len(frame.encode(0x20, bytes(biggest))), 4140)
        for payload in (bytes(biggest + 4), bytes(49), bytes(44)):
            with self.assertRaises(frame.FrameError):
                frame.encode(0x20, payload)
        self.refused("BAD_LENGTH", b"")
        self.refused("BAD_LENGTH", bytes(4141))

    def test_the_definitions_hang_together(self):
        data = frame.load_frame()
        ids = [message["id"] for message in data["messages"]]
        self.assertEqual(ids, sorted(set(ids)))
        for message in data["messages"]:
            self.assertEqual(message["payload_bytes"] % 4, 0, message["name"])
        offset = 0
        for field in data["block"]["descriptor"]:
            self.assertEqual(field["offset"], offset, field["name"])
            offset += field["bytes"]
        self.assertEqual(offset, data["block"]["descriptor_bytes"])

    def test_the_result_codes_shared_with_the_model_keep_their_names(self):
        shared = {str(code) for code in ErrorCode} - {"PERMISSION_DENIED"}
        self.assertEqual(shared - set(frame.load_frame()["results"]), set())


if __name__ == "__main__":
    unittest.main()
