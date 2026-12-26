"""The fixed values of the phone link (docs/PHONE_LINK.md): what the standard library can check of them."""

import base64
import hashlib
import hmac
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VECTORS = json.loads((ROOT / "docs" / "phone_link_vectors.json").read_text(encoding="utf-8"))
LABEL = "synwave-phone-v1"


def raw(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def text(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def mac(*parts):
    return text(hmac.new(raw(VECTORS["psk"]), "|".join((LABEL,) + parts).encode("ascii"), hashlib.sha256).digest())


class PhoneLinkVectors(unittest.TestCase):
    def test_greetings(self):
        hello = mac("hello", VECTORS["mode"], VECTORS["id"], VECTORS["phone_public"], VECTORS["phone_nonce"])
        self.assertEqual(hello, VECTORS["hello_mac"])
        self.assertEqual(mac("reply", hello, VECTORS["server_public"], VECTORS["server_nonce"]), VECTORS["reply_mac"])

    def test_keys_of_the_channel(self):
        salt = raw(VECTORS["phone_nonce"]) + raw(VECTORS["server_nonce"])
        prk = hmac.new(salt, raw(VECTORS["shared_secret"]) + raw(VECTORS["psk"]), hashlib.sha256).digest()
        first = hmac.new(prk, f"{LABEL}|keys".encode("ascii") + b"\x01", hashlib.sha256).digest()
        second = hmac.new(prk, first + f"{LABEL}|keys".encode("ascii") + b"\x02", hashlib.sha256).digest()
        self.assertEqual(text(first), VECTORS["key_phone_to_computer"])
        self.assertEqual(text(second), VECTORS["key_computer_to_phone"])

    def test_sealed_records_carry_a_tag(self):
        for record in VECTORS["records"]:
            self.assertEqual(len(raw(record["sealed"])), len(record["clear"].encode("utf-8")) + 16)
            json.loads(record["clear"])


if __name__ == "__main__":
    unittest.main()
