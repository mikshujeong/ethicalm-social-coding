"""Unit tests for fallback_api.py (Chong). All HTTP calls are mocked."""

import unittest
from unittest.mock import MagicMock, patch

import requests

import fallback_api

IPWHOIS_OK = {
    "success": True, "ip": "8.8.8.8", "city": "Mountain View",
    "region": "California", "country": "United States", "country_code": "US",
    "latitude": 37.4, "longitude": -122.1,
    "connection": {"asn": 15169, "org": "Google LLC"},
    "timezone": {"id": "America/Los_Angeles"},
}
IPAPI_COM_OK = {
    "status": "success", "query": "1.1.1.1", "city": "Sydney",
    "regionName": "New South Wales", "country": "Australia",
    "countryCode": "AU", "lat": -33.9, "lon": 151.2,
    "timezone": "Australia/Sydney", "isp": "Cloudflare", "org": "APNIC",
    "as": "AS13335 Cloudflare, Inc.",
}


def fake_response(status=200, json_data=None):
    response = MagicMock()
    response.status_code = status
    response.json.return_value = json_data
    return response


class TestConverters(unittest.TestCase):

    def test_ipwhois_converted_to_ipapi_fields(self):
        data = fallback_api._from_ipwhois(IPWHOIS_OK)
        self.assertEqual(data["country_name"], "United States")
        self.assertEqual(data["asn"], "AS15169")
        self.assertEqual(data["org"], "Google LLC")
        self.assertEqual(data["timezone"], "America/Los_Angeles")

    def test_ipwhois_failure_returns_none(self):
        self.assertIsNone(fallback_api._from_ipwhois({"success": False}))

    def test_ipapi_com_converted_to_ipapi_fields(self):
        data = fallback_api._from_ipapi_com(IPAPI_COM_OK)
        self.assertEqual(data["ip"], "1.1.1.1")
        self.assertEqual(data["region"], "New South Wales")
        self.assertEqual(data["asn"], "AS13335")

    def test_ipapi_com_failure_returns_none(self):
        self.assertIsNone(fallback_api._from_ipapi_com({"status": "fail"}))


class TestLookupBackup(unittest.TestCase):

    @patch("fallback_api.requests.get")
    def test_first_provider_answers(self, mock_get):
        mock_get.return_value = fake_response(200, IPWHOIS_OK)
        data = fallback_api.lookup_backup("8.8.8.8")
        self.assertEqual(data["source"], "ipwho.is")
        self.assertEqual(mock_get.call_count, 1)

    @patch("fallback_api.requests.get")
    def test_second_provider_used_when_first_rate_limited(self, mock_get):
        mock_get.side_effect = [fake_response(429), fake_response(200, IPAPI_COM_OK)]
        data = fallback_api.lookup_backup("1.1.1.1")
        self.assertEqual(data["source"], "ip-api.com")
        self.assertEqual(mock_get.call_count, 2)

    @patch("fallback_api.requests.get")
    def test_network_error_moves_to_next_provider(self, mock_get):
        mock_get.side_effect = [requests.ConnectionError(), fake_response(200, IPAPI_COM_OK)]
        self.assertEqual(fallback_api.lookup_backup("1.1.1.1")["source"], "ip-api.com")

    @patch("fallback_api.requests.get")
    def test_all_providers_fail_returns_none(self, mock_get):
        mock_get.side_effect = requests.Timeout()
        self.assertIsNone(fallback_api.lookup_backup("8.8.8.8"))


class TestGetDetailsWithFallback(unittest.TestCase):

    @patch("fallback_api.lookup_backup")
    def test_primary_success_skips_backups(self, mock_backup):
        primary = MagicMock(return_value={"ip": "8.8.8.8"})
        data = fallback_api.get_details_with_fallback("8.8.8.8", primary)
        self.assertEqual(data["source"], "ipapi.co")
        mock_backup.assert_not_called()

    @patch("builtins.print")
    @patch("fallback_api.lookup_backup", return_value={"ip": "8.8.8.8", "source": "ipwho.is"})
    def test_primary_failure_uses_backups(self, mock_backup, _print):
        primary = MagicMock(return_value=None)
        data = fallback_api.get_details_with_fallback("8.8.8.8", primary)
        self.assertEqual(data["source"], "ipwho.is")
        mock_backup.assert_called_once_with("8.8.8.8")


if __name__ == "__main__":
    unittest.main()
