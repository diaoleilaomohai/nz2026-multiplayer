import unittest

from tpdu import Frame, StreamDecoder, encode_server_encrypted_body


class OuterFrameContract(unittest.TestCase):
    def test_recovered_server_prefix_and_big_endian_lengths(self):
        known = bytes.fromhex("55 0e 00 04 00 00 00 0c 00 00 00 03 61 62 63")
        self.assertEqual(encode_server_encrypted_body(b"abc"), known)

    def test_fragmented_and_coalesced_tcp_input(self):
        known = bytes.fromhex("55 0e 00 04 00 00 00 0c 00 00 00 03 61 62 63")
        reader = StreamDecoder()
        self.assertEqual(reader.feed(known[:5]), [])
        self.assertEqual(reader.feed(known[5:14]), [])
        frames = reader.feed(known[14:] + known + known[:2])
        self.assertEqual([f.body for f in frames], [b"abc", b"abc"])
        self.assertEqual(len(reader.buffer), 2)
        with self.assertRaisesRegex(ValueError,"inside"):
            reader.finish()
        reader.feed(known[2:])
        reader.finish()

    def test_header_extension_is_separate_from_body(self):
        reader = StreamDecoder()
        known = bytes.fromhex("55 0e 01 07 00 00 00 0f 00 00 00 02 01 02 03 aa bb")
        frame = reader.feed(known)[0]
        self.assertEqual(frame.extra_header, b"\x01\x02\x03")
        self.assertEqual(frame.body, b"\xaa\xbb")
        self.assertEqual(frame.encode(), known)

    def test_bad_signature_and_unbounded_lengths_are_refused(self):
        for known in (bytes.fromhex("54 0e 00 04 00 00 00 0c 00 00 00 00"),
                      bytes.fromhex("55 0e 00 04 00 00 00 0b 00 00 00 00"),
                      bytes.fromhex("55 0e 00 04 00 00 00 0c 00 40 00 00")):
            with self.assertRaises(ValueError):
                StreamDecoder().feed(known)


if __name__ == "__main__":
    unittest.main(verbosity=2)
