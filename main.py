"""
main.py — Network Monitoring Tool
GEC Bhavnagar — Computer Networks PBL Activity 1 (Micro Project)

Run with:  python main.py
Then pick a module from the menu. No values are hard-coded here — the
interface, subnet, gateway, etc. are all detected at runtime (see config.py
to change targets/intervals).
"""

import argparse
import socket
import sys
import time

import config
from modules import net_utils, traffic_monitor, host_discovery, latency_monitor, \
    traffic_composition, traceroute, history_logger


def print_system_banner():
    """
    Print hostname, IPv4 address, subnet and current date/time — required on
    every screenshot per the assignment's individual-submission evidence rule.
    """
    hostname = socket.gethostname()
    try:
        ip, iface = net_utils.get_local_ip_and_interface()
        netmask = net_utils.get_netmask_for_interface(iface)
        network = net_utils.compute_subnet(ip, netmask)
        subnet_str = str(network)
    except Exception:
        ip, iface, subnet_str = "unknown", "unknown", "unknown"

    now = time.strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 60)
    print(f" Hostname : {hostname}")
    print(f" IPv4     : {ip}   Interface: {iface}")
    print(f" Subnet   : {subnet_str}")
    print(f" Date/Time: {now}")
    print("=" * 60)


def cmd_list_interfaces(_args):
    print("Available interfaces:")
    for name in traffic_monitor.list_interfaces():
        print(f"  - {name}")


def cmd_traffic(args):
    interface = args.interface or _auto_interface()
    traffic_monitor.monitor_interface(interface, interval=config.TRAFFIC_SAMPLE_INTERVAL)


def cmd_discover(args):
    interface = args.interface
    ip, netmask, iface, network = host_discovery.discover_subnet(interface)
    print(f"Local IP: {ip}   Netmask: {netmask}   Interface: {iface}")
    print(f"Scanning subnet {network} ({network.num_addresses - 2} usable hosts)...")

    def progress(done, total):
        print(f"\rScanned {done}/{total}", end="", flush=True)

    devices = host_discovery.scan_subnet(network, config.SCAN_MAX_WORKERS, progress)
    print()
    host_discovery.print_devices(devices)


def cmd_latency(_args):
    latency_monitor.monitor_latency(
        config.PING_TARGETS,
        interval=config.PING_INTERVAL,
        window_size=config.PING_WINDOW_SIZE,
    )


def cmd_capture(args):
    interface = args.interface or _auto_interface()
    summary = traffic_composition.capture_and_analyse(
        interface,
        packet_count=config.CAPTURE_PACKET_COUNT,
        duration=config.CAPTURE_DURATION,
    )
    traffic_composition.print_summary(summary)


def cmd_traceroute(args):
    target = args.target or "8.8.8.8"
    print(f"Tracing route to {target} (max {config.TRACEROUTE_MAX_HOPS} hops)...\n")
    traceroute.trace(target, max_hops=config.TRACEROUTE_MAX_HOPS, timeout=config.TRACEROUTE_TIMEOUT)


def cmd_log(args):
    interface = args.interface or _auto_interface()
    gateway = net_utils.get_default_gateway() or "8.8.8.8"
    duration = args.duration or config.HISTORY_LOG_DURATION
    history_logger.log_history(
        interface, gateway, config.HISTORY_CSV_FILE,
        interval=config.HISTORY_LOG_INTERVAL, duration=duration,
    )


def cmd_chart(_args):
    history_logger.plot_history(config.HISTORY_CSV_FILE)


def _auto_interface():
    _, iface = net_utils.get_local_ip_and_interface()
    return iface


MENU = {
    "1": ("Interface Traffic Monitor (C1)", cmd_traffic),
    "2": ("Local Subnet Host Discovery (C2)", cmd_discover),
    "3": ("Reachability & Latency Monitor (C3)", cmd_latency),
    "4": ("Traffic Composition Analyser (C4)", cmd_capture),
    "5": ("Path Trace / Traceroute (E7)", cmd_traceroute),
    "6": ("Log history to CSV (E3)", cmd_log),
    "7": ("Plot history chart from CSV (E3)", cmd_chart),
    "8": ("List available interfaces", cmd_list_interfaces),
}


def interactive_menu():
    
    while True:
        print_system_banner()
        print("\n=== Network Monitoring Tool ===")
        for key, (label, _fn) in MENU.items():
            print(f"  {key}. {label}")
        print("  0. Exit")
        choice = input("Select an option: ").strip()
        if choice == "0":
            sys.exit(0)
        if choice not in MENU:
            print("Invalid choice.")
            continue

        interface, target, duration = None, None, None

        if choice in ("1", "4"):  # traffic monitor (C1), packet capture (C4)
            entered = input("Interface name (Enter to auto-detect, or type a name from option 8): ").strip()
            interface = entered or None
        if choice == "5":  # traceroute (E7)
            entered = input("Target host/IP (Enter for 8.8.8.8): ").strip()
            target = entered or None
        if choice == "6":  # history logging (E3)
            entered = input("Interface name (Enter to auto-detect): ").strip()
            interface = entered or None
            dur = input(f"Duration in seconds (Enter for {config.HISTORY_LOG_DURATION}): ").strip()
            duration = int(dur) if dur.isdigit() else None

        label, fn = MENU[choice]
        args = argparse.Namespace(interface=interface, target=target, duration=duration)
        try:
            fn(args)
        except Exception as exc:
            print(f"Error: {exc}")


def build_arg_parser():
    parser = argparse.ArgumentParser(description="Network Monitoring Tool")
    parser.add_argument("--module", choices=[
        "traffic", "discover", "latency", "capture", "traceroute", "log", "chart", "list-interfaces"
    ], help="Run a specific module directly instead of the interactive menu.")
    parser.add_argument("--interface", help="Network interface name to use (overrides auto-detect).")
    parser.add_argument("--target", help="Target host for traceroute.")
    parser.add_argument("--duration", type=int, help="Duration in seconds (for history logging).")
    return parser


def main():
    parser = build_arg_parser()
    args = parser.parse_args()

    dispatch = {
        "traffic": cmd_traffic, "discover": cmd_discover, "latency": cmd_latency,
        "capture": cmd_capture, "traceroute": cmd_traceroute, "log": cmd_log,
        "chart": cmd_chart, "list-interfaces": cmd_list_interfaces,
    }

    if args.module:
        print_system_banner()
        try:
            dispatch[args.module](args)
        except Exception as exc:
            print(f"Error: {exc}")
            sys.exit(1)
    else:
        interactive_menu()


if __name__ == "__main__":
    main()
