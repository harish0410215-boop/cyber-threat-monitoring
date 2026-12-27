import unittest

from backend.security import create_token, hash_password, read_token, verify_password

KEY = "k" * 32


class SecurityTests(unittest.TestCase):
    def test_password(self):
        stored = hash_password("correct-horse")
        self.assertNotIn("correct-horse", stored)
        self.assertTrue(verify_password("correct-horse", stored))
        self.assertFalse(verify_password("wrong-password", stored))

    def test_token(self):
        token = create_token(1, 0, KEY)
        self.assertEqual(read_token(token, KEY)["uid"], 1)
        self.assertIsNone(read_token(token, "x" * 32))
        self.assertIsNone(read_token(token + "0", KEY))
        self.assertIsNone(read_token("garbage", KEY))
        self.assertIsNone(read_token(create_token(1, 0, KEY, minutes=-1), KEY))
