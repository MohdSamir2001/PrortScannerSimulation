#!/usr/bin/env python3
"""Check TCP ports on a loopback address."""

import argparse
import concurrent.futures
import errno
import ipaddress
import socket
import sys
from typing import Iterable


DEFAULT_PORTS = (22, 53, 80, 443, 3000, 5000, 8000, 8080, 8443, 9000)
MAX_PORTS = 256


def parse_ports(value: str) -> list[int]:
    ports: set[int] = set()
    try:
        for item in value.split(","):
            item = item.strip()
            if not item:
                raise ValueError("empty port entry")
            if "-" in item:
                start_text, end_text = item.split("-", 1)
                start, end = int(start_text), int(end_text)
                if start < 1 or end > 65535:
                    raise ValueError(f"ports must be between 1 and 65535: {item}")
                if start > end:
                    raise ValueError(f"reversed range: {item}")
                if end - start + 1 > MAX_PORTS:
                    raise ValueError(f"select no more than {MAX_PORTS} ports")
                ports.update(range(start, end + 1))
            else:
                ports.add(int(item))
    except ValueError as error:
        raise argparse.ArgumentTypeError(f"invalid port list: {error}") from error

    if not ports or any(port < 1 or port > 65535 for port in ports):
        raise argparse.ArgumentTypeError("ports must be between 1 and 65535")
    if len(ports) > MAX_PORTS:
        raise argparse.ArgumentTypeError(f"select no more than {MAX_PORTS} ports")
    return sorted(ports)


def loopback_address(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("address must be a loopback IP (127.0.0.1 or ::1)") from error
    if not address.is_loopback:
        raise argparse.ArgumentTypeError("only loopback addresses are allowed")
    return address


def check_port(address: ipaddress.IPv4Address | ipaddress.IPv6Address, port: int, timeout: float) -> bool:
    family = socket.AF_INET6 if address.version == 6 else socket.AF_INET
    endpoint = (str(address), port, 0, 0) if family == socket.AF_INET6 else (str(address), port)
    with socket.socket(family, socket.SOCK_STREAM) as connection:
        connection.settimeout(timeout)
        result = connection.connect_ex(endpoint)
    if result == 0:
        return True
    if result == errno.ECONNREFUSED:
        return False
    raise OSError(result, f"could not check {address}:{port}: {errno.errorcode.get(result, 'socket error')}")


def scan(
    address: ipaddress.IPv4Address | ipaddress.IPv6Address,
    ports: Iterable[int],
    timeout: float,
    workers: int,
) -> list[int]:
    selected_ports = list(ports)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        results = executor.map(lambda port: check_port(address, port, timeout), selected_ports)
        return [port for port, is_open in zip(selected_ports, results) if is_open]


def positive_timeout(value: str) -> float:
    try:
        timeout = float(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("timeout must be a number") from error
    if not 0.05 <= timeout <= 5:
        raise argparse.ArgumentTypeError("timeout must be between 0.05 and 5 seconds")
    return timeout


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check selected TCP ports on this machine's loopback interface only."
    )
    parser.add_argument("--address", type=loopback_address, default=loopback_address("127.0.0.1"))
    parser.add_argument(
        "--ports",
        type=parse_ports,
        default=list(DEFAULT_PORTS),
        help="comma-separated ports and ranges (maximum 256 ports)",
    )
    parser.add_argument("--timeout", type=positive_timeout, default=0.3, help="per-port timeout, 0.05-5 seconds")
    parser.add_argument("--workers", type=int, choices=range(1, 33), default=8, help="parallel checks, 1-32")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        open_ports = scan(args.address, args.ports, args.timeout, args.workers)
    except OSError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if open_ports:
        for port in open_ports:
            print(f"OPEN tcp://{args.address}:{port}")
    else:
        print(f"No open TCP ports found on {args.address} ({len(args.ports)} checked)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
