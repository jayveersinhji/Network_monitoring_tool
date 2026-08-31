"""
host_discovery.py  —  Module C2: Local Subnet Host Discovery

Determines the host's own IP/subnet from the OS at runtime (never hard-coded),
derives the usable address range, and sweeps it in parallel to find which
devices currently respond. Reports IP, MAC (from the ARP cache) and hostname
(via reverse DNS) for each device found.
"""

import concurrent.futures

from . import net_utils


def discover_subnet(interface_name=None):
    """
    Returns (ip_address, netmask, interface_name, network) for the current host,
    auto-detecting whatever is not supplied.
    """
    if interface_name is None:
        ip_address, interface_name = net_utils.get_local_ip_and_interface()
    else:
        ip_address = net_utils.get_ip_for_interface(interface_name)

    netmask = net_utils.get_netmask_for_interface(interface_name)
    network = net_utils.compute_subnet(ip_address, netmask)
    return ip_address, netmask, interface_name, network


def scan_subnet(network, max_workers=60, progress_callback=None):
    """
    Ping-sweep every usable host address in `network` in parallel, then look
    up MAC (ARP cache) and hostname (reverse DNS) for whichever ones reply.

    Args:
        network: an ipaddress.IPv4Network, e.g. from discover_subnet().
        max_workers: number of concurrent ping threads.
        progress_callback: optional callback(done_count, total_count).

    Returns: list of dicts: [{"ip": ..., "mac": ..., "hostname": ...}, ...]
    """
    hosts = list(network.hosts())
    total = len(hosts)
    alive_ips = []
    done = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        future_to_ip = {pool.submit(net_utils.ping_once, ip, 500): ip for ip in hosts}
        for future in concurrent.futures.as_completed(future_to_ip):
            ip = future_to_ip[future]
            alive, _rtt = future.result()
            if alive:
                alive_ips.append(ip)
            done += 1
            if progress_callback:
                progress_callback(done, total)

    # Ping a device once and it usually lands in the OS ARP cache, so read
    # it now to attach MAC addresses to whatever we found alive.
    arp_table = net_utils.get_arp_table()

    devices = []
    for ip in alive_ips:
        devices.append({
            "ip": str(ip),
            "mac": arp_table.get(str(ip), "?"),
            "hostname": net_utils.resolve_hostname(ip),
        })
    devices.sort(key=lambda d: tuple(int(p) for p in d["ip"].split(".")))
    return devices


def print_devices(devices):
    print(f"\n{'IP Address':<16}{'MAC Address':<20}{'Hostname'}")
    print("-" * 60)
    for d in devices:
        print(f"{d['ip']:<16}{d['mac']:<20}{d['hostname']}")
    print(f"\n{len(devices)} device(s) responded.")
