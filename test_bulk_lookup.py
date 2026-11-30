"""Unit tests for bulk_lookup.py (Lee). The API lookup is faked."""

import csv
import os
import tempfile
import unittest

from bulk_lookup import (CSV_FIELDS, bulk_lookup, classify, export_csv,
                         read_ip_list, summarize)


def fake_lookup(ip):
    return {"ip": ip, "city": "Mountain View", "country_name": "United States",
            "country_code": "US", "org": "Google LLC", "asn": "AS15169"}


class TestBulkLookup(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def test_read_ip_list_skips_blanks_and_comments(self):
        with open(self.path("ips.txt"), "w") as f:
            f.write("# office routers\n8.8.8.8\n\n1.1.1.1  # cloudflare\n   \n")
        self.assertEqual(read_ip_list(self.path("ips.txt")), ["8.8.8.8", "1.1.1.1"])

    def test_classify(self):
        self.assertEqual(classify("8.8.8.8"), "ok")
        self.assertEqual(classify("192.168.1.1"), "private")
        self.assertEqual(classify("100.64.0.5"), "private")   # CGNAT
        self.assertEqual(classify("300.1.1.1"), "invalid")

    def test_bulk_lookup_statuses(self):
        rows = bulk_lookup(["8.8.8.8", "10.0.0.1", "abc"], fake_lookup)
        statuses = [r["status"] for r in rows]
        self.assertEqual(statuses[0], "OK")
        self.assertIn("Private", statuses[1])
        self.assertIn("Invalid", statuses[2])
        self.assertEqual(rows[0]["org"], "Google LLC")

    def test_private_and_invalid_not_sent_to_api(self):
        calls = []
        bulk_lookup(["10.0.0.1", "abc"], lambda ip: calls.append(ip))
        self.assertEqual(calls, [])

    def test_duplicates_looked_up_once(self):
        calls = []

        def counting_lookup(ip):
            calls.append(ip)
            return fake_lookup(ip)

        rows = bulk_lookup(["8.8.8.8", "8.8.8.8"], counting_lookup)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(calls), 1)

    def test_failed_lookup(self):
        rows = bulk_lookup(["8.8.8.8"], lambda ip: None)
        self.assertEqual(rows[0]["status"], "Lookup failed")

    def test_export_csv(self):
        rows = bulk_lookup(["8.8.8.8", "10.0.0.1"], fake_lookup)
        out = export_csv(rows, self.path("out.csv"))
        with open(out, newline="") as f:
            data = list(csv.DictReader(f))
        self.assertEqual(list(data[0].keys()), CSV_FIELDS)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["asn"], "AS15169")

    def test_summarize(self):
        rows = bulk_lookup(["8.8.8.8", "1.1.1.1", "abc"], fake_lookup)
        self.assertEqual(summarize(rows)["OK"], 2)


if __name__ == "__main__":
    unittest.main()
