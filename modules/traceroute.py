"""
traceroute.py  —  Module E7: Path Trace Utility

Implements a traceroute-equivalent by controlling TTL manually and issuing
one OS ping per hop, incrementing the TTL each time (rather than shelling
out to `tracert` and parsing its full multi-hop output).

NOTE ON RAW SOCKETS: an earlier version of this module built and sent raw
ICMP packets directly via Python sockets. On Windows, raw ICMP sockets are
frequently blocked by the Windows Filtering Platform even when running as
Administrator, independently of any firewall rule -- this was confirmed by
testing (`ping` succeeded while the raw-socket version consistently timed
out on every hop, including the first). To keep the tool reliable across
machines, this version instead issues the TTL-incrementing logic itself in
Python but delegates the actual ICMP send/receive to the OS `ping` command
per hop, which does not run into that restriction. The traceroute algorithm
(TTL loop, detecting Time-Exceeded vs. Echo-Reply, per-hop RTT) is still
implemented here, not by calling `tracert` and parsing its output.
"""

import platform
import re
import socket
import subprocess
import time


def _ping_with_ttl(destination_ip, ttl, timeout_s):
    """
    Issue a single ping to `destination_ip` with a specific TTL.
    Returns (hop_ip: str|None, rtt_ms: float|None, reached: bool).
    """
    system = platform.system().lower()
    timeout_ms = int(timeout_s * 1000)

    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), "-i", str(ttl), destination_ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(timeout_s))), "-t", str(ttl), destination_ip]

    start = time.time()
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=timeout_s + 1, text=True,
        )
    except Exception:
        return None, None, False
    elapsed_ms = (time.time() - start) * 1000
    out = result.stdout

    if system == "windows":
        if "TTL expired in transit" in out:
            m = re.search(r"Reply from ([\d.]+): TTL expired in transit", out)
            return (m.group(1) if m else None), elapsed_ms, False
        if "Reply from" in out and "bytes=" in out:
            m = re.search(r"Reply from ([\d.]+): bytes=", out)
            hop_ip = m.group(1) if m else None
            reached = (hop_ip == destination_ip)
            return hop_ip, elapsed_ms, reached
        return None, None, False
    else:
        if "Time to live exceeded" in out or "time exceeded" in out.lower():
            m = re.search(r"From ([\d.]+)", out)
            return (m.group(1) if m else None), elapsed_ms, False
        if "bytes from" in out:
            m = re.search(r"bytes from ([\d.]+)", out)
            hop_ip = m.group(1) if m else None
            reached = (hop_ip == destination_ip)
            return hop_ip, elapsed_ms, reached
        return None, None, False


def trace(destination, max_hops=30, timeout=2.0):
    """
    Trace the path to `destination` by pinging it once per TTL value,
    starting at 1 and increasing, until the destination itself replies or
    max_hops is reached.

    Returns: list of dicts, one per hop:
        {"ttl": int, "ip": str|None, "rtt_ms": float|None, "reached": bool}
    """
    dest_ip = socket.gethostbyname(destination)
    hops = []

    try:
        for ttl in range(1, max_hops + 1):
            hop_ip, rtt_ms, reached = _ping_with_ttl(dest_ip, ttl, timeout)

            hops.append({"ttl": ttl, "ip": hop_ip, "rtt_ms": rtt_ms, "reached": reached})
            if hop_ip:
                print(f"{ttl:>3}  {hop_ip:<18}{rtt_ms:.1f} ms" + ("  <- destination reached" if reached else ""))
            else:
                print(f"{ttl:>3}  * * * (timeout)")

            if reached:
                break
    except KeyboardInterrupt:
        print("\nStopped by user.")

    return hops
