"""Unit tests for subnet_calc.py (Madrid). Run: python -m unittest -v"""

import unittest

from subnet_calc import calculate_subnet, subnet_rows


class TestSubnetCalculator(unittest.TestCase):

    def test_ipv4_slash24(self):
        info = calculate_subnet("192.168.1.0/24")
        self.assertEqual(info["network"], "192.168.1.0")
        self.assertEqual(info["netmask"], "255.255.255.0")
        self.assertEqual(info["wildcard"], "0.0.0.255")
        self.assertEqual(info["broadcast"], "192.168.1.255")
        self.assertEqual(info["first_host"], "192.168.1.1")
        self.assertEqual(info["last_host"], "192.168.1.254")
        self.assertEqual(info["usable_hosts"], 254)
        self.assertEqual(info["total_addresses"], 256)

    def test_host_address_uses_containing_network(self):
        info = calculate_subnet("10.0.0.77/26")
        self.assertEqual(info["cidr"], "10.0.0.64/26")
        self.assertEqual(info["broadcast"], "10.0.0.127")
        self.assertEqual(info["usable_hosts"], 62)

    def test_slash30_point_to_point(self):
        info = calculate_subnet("172.16.0.0/30")
        self.assertEqual(info["usable_hosts"], 2)
        self.assertEqual(info["first_host"], "172.16.0.1")
        self.assertEqual(info["last_host"], "172.16.0.2")

    def test_slash31_has_two_usable_hosts(self):
        info = calculate_subnet("10.1.1.0/31")
        self.assertEqual(info["usable_hosts"], 2)
        self.assertIn("N/A", info["broadcast"])

    def test_slash32_single_host(self):
        info = calculate_subnet("8.8.8.8/32")
        self.assertEqual(info["usable_hosts"], 1)
        self.assertEqual(info["first_host"], "8.8.8.8")

    def test_ipv6_slash64(self):
        info = calculate_subnet("2001:db8::/64")
        self.assertEqual(info["version"], 6)
        self.assertEqual(info["total_addresses"], 2 ** 64)
        self.assertNotIn("wildcard", info)
        self.assertIn("N/A", info["broadcast"])

    def test_missing_prefix_raises(self):
        with self.assertRaises(ValueError):
            calculate_subnet("192.168.1.1")

    def test_invalid_input_raises(self):
        for bad in ("999.1.1.1/24", "10.0.0.0/33", "hello/24", ""):
            with self.assertRaises(ValueError):
                calculate_subnet(bad)

    def test_rows_for_display(self):
        labels = [label for label, _ in subnet_rows(calculate_subnet("192.168.1.0/24"))]
        self.assertIn("Wildcard mask", labels)
        self.assertIn("Usable hosts", labels)


if __name__ == "__main__":
    unittest.main()
