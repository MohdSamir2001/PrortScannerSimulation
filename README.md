# Loopback Port Check

A small, independent Python command-line utility that checks whether selected
TCP ports accept connections on this machine's loopback interface. It uses
only Python's standard library and does not contact remote hosts.

## Run

```sh
python3 loopback_check.py
python3 loopback_check.py --ports 8000-8010,8080
python3 loopback_check.py --address ::1 --ports 3000,5000
```

Only loopback IP addresses (`127.0.0.1`, `::1`, and other loopback addresses)
are accepted. A maximum of 256 ports can be selected per run; concurrency and
connection timeout are bounded. The tool reports listening ports only and
does not identify services or test for vulnerabilities.

## Tests

```sh
python3 -m unittest -v
```
