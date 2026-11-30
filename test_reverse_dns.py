import socket
import unittest

from reverse_dns import reverse_dns_rows, reverse_lookup


def fake_resolver(ip):
    return ("dns.google", ["8.8.8.8.in-addr.arpa"], [ip])


def no_ptr_resolver(ip):
    raise socket.herror(1, "Unknown host")


def offline_resolver(ip):
    raise socket.gaierror(-2, "Name or service not known")


class TestReverseDNS(unittest.TestCase):

    def test_hostname_found(self):
        info = reverse_lookup("8.8.8.8", resolver=fake_resolver)
        self.assertEqual(info["hostname"], "dns.google")
        self.assertIsNone(info["error"])

    def test_ptr_query_ipv4(self):
        info = reverse_lookup("8.8.8.8", resolver=fake_resolver)
        self.assertEqual(info["ptr_query"], "8.8.8.8.in-addr.arpa")

    def test_ptr_query_ipv6(self):
        info = reverse_lookup("2001:4860:4860::8888", resolver=fake_resolver)
        self.assertTrue(info["ptr_query"].endswith(".ip6.arpa"))
        self.assertEqual(info["version"], 6)

    def test_no_ptr_record(self):
        info = reverse_lookup("1.2.3.4", resolver=no_ptr_resolver)
        self.assertIsNone(info["hostname"])
        self.assertIn("No PTR", info["error"])

    def test_dns_failure_handled(self):
        info = reverse_lookup("1.2.3.4", resolver=offline_resolver)
        self.assertIn("DNS lookup failed", info["error"])

    def test_private_address_gets_note(self):
        info = reverse_lookup("192.168.1.1", resolver=no_ptr_resolver)
        self.assertIn("note", info)

    def test_invalid_ip_raises(self):
        with self.assertRaises(ValueError):
            reverse_lookup("not-an-ip", resolver=fake_resolver)

    def test_rows_show_error_when_no_hostname(self):
        rows = dict(reverse_dns_rows(reverse_lookup("1.2.3.4", resolver=no_ptr_resolver)))
        self.assertIn("No PTR", rows["Hostname"])


if __name__ == "__main__":
    unittest.main()