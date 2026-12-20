import argparse
import ipaddress
import socket
import unittest

from loopback_check import check_port, loopback_address, parse_ports


class PortParsingTests(unittest.TestCase):
    def test_expands_ranges_and_sorts(self):
        self.assertEqual(parse_ports("80, 20-22,22"), [20, 21, 22, 80])

    def test_rejects_non_loopback_addresses(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            loopback_address("192.0.2.1")

    def test_rejects_more_than_limit(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_ports("1-257")

    def test_rejects_ranges_outside_port_bounds(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_ports("1-65536")


class LocalPortCheckTests(unittest.TestCase):
    def test_detects_a_listening_loopback_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            self.assertTrue(check_port(ipaddress.ip_address("127.0.0.1"), port, 0.2))


if __name__ == "__main__":
    unittest.main()
