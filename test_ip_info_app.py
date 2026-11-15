"""
test_ip_info_app.py
===================
Unit tests for ip_info_app.py (quality assurance).

The API calls are replaced with fake ("mocked") responses, so these tests
run without internet access and never use up the ipapi.co rate limit.

Run with:
    python -m unittest -v
"""

import ipaddress
import unittest
from unittest import mock

import requests

import ip_info_app as app


def fake_response(status=200, json_data=None):
    """Build a fake requests.Response-like object."""
    resp = mock.Mock()
    resp.status_code = status
    resp.json.return_value = json_data or {}
    if status >= 400:
        resp.raise_for_status.side_effect = requests.exceptions.HTTPError(str(status))
    return resp


class TestOfflineAnalysis(unittest.TestCase):
    def test_ipv4_classes(self):
        self.assertEqual(app.ipv4_class(10), "A")
        self.assertEqual(app.ipv4_class(172), "B")
        self.assertEqual(app.ipv4_class(192), "C")
        self.assertEqual(app.ipv4_class(224), "D (Multicast)")
        self.assertEqual(app.ipv4_class(250), "E (Experimental)")

    def test_scopes(self):
        cases = {
            "8.8.8.8": "Public",
            "192.168.1.10": "Private",
            "127.0.0.1": "Loopback",
            "100.64.1.1": "Shared / CGNAT",
            "0.0.0.0": "Unspecified",
            "fe80::1": "Link-local",
            "fd00::1": "Private",
            "2001:4860:4860::8888": "Public",
        }
        for text, expected in cases.items():
            with self.subTest(ip=text):
                scope = app.ip_scope(ipaddress.ip_address(text))
                self.assertTrue(scope.startswith(expected), scope)

    def test_analyze_ipv4_binary(self):
        rows = dict(app.analyze_ip(" 192.168.1.1 "))
        self.assertEqual(rows["Version"], "IPv4")
        self.assertEqual(rows["Binary"], "11000000.10101000.00000001.00000001")

    def test_analyze_ipv6_expanded(self):
        rows = dict(app.analyze_ip("2001:db8::1"))
        self.assertEqual(rows["Expanded"], "2001:0db8:0000:0000:0000:0000:0000:0001")

    def test_analyze_invalid(self):
        with self.assertRaises(ValueError):
            app.analyze_ip("999.1.1.1")


class TestApiFunctions(unittest.TestCase):
    @mock.patch("ip_info_app.requests.get")
    def test_get_public_ip_success(self, mock_get):
        mock_get.return_value = fake_response(json_data={"ip": "203.0.113.5"})
        self.assertEqual(app.get_public_ip(app.IPV4_URL), "203.0.113.5")

    @mock.patch("ip_info_app.requests.get")
    def test_get_public_ip_no_ipv6(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError()
        self.assertIsNone(app.get_public_ip(app.IPV6_URL))

    @mock.patch("ip_info_app.requests.get")
    def test_details_success(self, mock_get):
        mock_get.return_value = fake_response(json_data={"ip": "8.8.8.8", "city": "Mountain View"})
        self.assertEqual(app.get_ip_details("8.8.8.8")["city"], "Mountain View")

    @mock.patch("ip_info_app.requests.get")
    def test_details_rate_limited(self, mock_get):
        mock_get.return_value = fake_response(status=429)
        with mock.patch("builtins.print"):
            self.assertIsNone(app.get_ip_details("8.8.8.8"))

    @mock.patch("ip_info_app.requests.get")
    def test_details_api_error_field(self, mock_get):
        mock_get.return_value = fake_response(json_data={"error": True, "reason": "Reserved IP Address"})
        with mock.patch("builtins.print"):
            self.assertIsNone(app.get_ip_details("10.0.0.1"))


class TestDisplayAndReport(unittest.TestCase):
    def test_zero_coordinates_are_kept(self):
        rows = dict(app.details_to_rows({"ip": "1.2.3.4", "latitude": 0, "longitude": 0}))
        self.assertEqual(rows["Latitude"], 0)
        self.assertEqual(rows["City"], "N/A")
        self.assertIn("q=0,0", rows["Map Link"])

    def test_lookup_rejects_private_ip_without_api_call(self):
        with mock.patch("builtins.input", return_value="192.168.0.1"), \
             mock.patch("ip_info_app.requests.get") as mock_get, \
             mock.patch("builtins.print"):
            app.lookup_other_ip()
            mock_get.assert_not_called()

    def test_save_report_writes_json(self):
        app.last_result = {"ipv4": "203.0.113.5"}
        with mock.patch("builtins.open", mock.mock_open()) as m, \
             mock.patch("builtins.print"):
            app.save_report()
            m.assert_called_once()


if __name__ == "__main__":
    unittest.main()
