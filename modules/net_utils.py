"""
net_utils.py
------------
Small helper functions shared by several modules, so that no module has to
hard-code an IP address, interface name or subnet value. Everything here is
detected at runtime.
"""

import socket
import subprocess
import platform
import ipaddress
import psutil


def get_local_ip_and_interface():
    """
    Discover the IPv4 address and interface name currently used to reach the
    internet, without sending any real data.

    Returns: (ip_address: str, interface_name: str)
    """
    # Opening a UDP "connection" to a public IP does not actually send packets
    # for UDP with no data — the OS just picks a route, which reveals the
    # local IP address that would be used.
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("8.8.8.8", 80))
        local_ip = probe.getsockname()[0]
    finally:
        probe.close()

    for iface, snics in psutil.net_if_addrs().items():
        for snic in snics:
            if snic.family == socket.AF_INET and snic.address == local_ip:
                return local_ip, iface

    raise RuntimeError(
        "Could not auto-detect the active network interface. "
        "Pass --interface <name> explicitly (see `python main.py --list-interfaces`)."
    )


def get_ip_for_interface(interface_name):
    """Return the IPv4 address configured on a specific named interface."""
    for iface, snics in psutil.net_if_addrs().items():
        if iface == interface_name:
            for snic in snics:
                if snic.family == socket.AF_INET:
                    return snic.address
    raise RuntimeError(f"No IPv4 address found for interface '{interface_name}'.")


def get_netmask_for_interface(interface_name):
    """Return the IPv4 netmask string configured on `interface_name`."""
    for iface, snics in psutil.net_if_addrs().items():
        if iface == interface_name:
            for snic in snics:
                if snic.family == socket.AF_INET:
                    return snic.netmask
    raise RuntimeError(f"No IPv4 netmask found for interface '{interface_name}'.")


def compute_subnet(ip_address, netmask):
    """Given an IP and netmask, return the ipaddress.IPv4Network for the LAN."""
    return ipaddress.IPv4Network(f"{ip_address}/{netmask}", strict=False)


def get_default_gateway():
    """
    Best-effort default gateway detection.
    Uses `route print` on Windows and `ip route` / `netstat -rn` elsewhere,
    since there is no single cross-platform stdlib call for this.
    """
    system = platform.system().lower()
    try:
        if system == "windows":
            output = subprocess.check_output(["ipconfig"], text=True, stderr=subprocess.DEVNULL)
            for line in output.splitlines():
                if "Default Gateway" in line:
                    parts = line.split(":")
                    if len(parts) == 2:
                        gw = parts[1].strip()
                        if gw:
                            return gw
        else:
            output = subprocess.check_output(["ip", "route"], text=True, stderr=subprocess.DEVNULL)
            for line in output.splitlines():
                if line.startswith("default"):
                    return line.split()[2]
    except Exception:
        pass
    return None


def ping_once(ip_address, timeout_ms=1000):
    """
    Send a single ICMP ping using the OS `ping` command (works without
    admin/root rights, unlike raw ICMP sockets). Returns (alive: bool, rtt_ms: float|None).
    """
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), str(ip_address)]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, timeout_ms // 1000)), str(ip_address)]

    try:
        result = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=(timeout_ms / 1000) + 1, text=True,
        )
    except Exception:
        return False, None

    if result.returncode != 0:
        return False, None

    rtt_ms = None
    out = result.stdout
    try:
        if system == "windows" and "time=" in out:
            rtt_ms = float(out.split("time=")[1].split("ms")[0].strip())
        elif system == "windows" and "time<" in out:
            rtt_ms = 1.0
        elif "time=" in out:
            rtt_ms = float(out.split("time=")[1].split(" ")[0])
    except (IndexError, ValueError):
        rtt_ms = None

    return True, rtt_ms


def resolve_hostname(ip_address):
    """Reverse-resolve an IP to a hostname; returns '?' if it fails."""
    try:
        return socket.gethostbyaddr(str(ip_address))[0]
    except Exception:
        return "?"


def get_arp_table():
    """Parse the OS ARP cache into a {ip: mac} dict, best-effort."""
    mapping = {}
    try:
        output = subprocess.check_output(["arp", "-a"], text=True, stderr=subprocess.DEVNULL)
        for line in output.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0].count(".") == 3:
                mapping[parts[0]] = parts[1]
    except Exception:
        pass
    return mapping
