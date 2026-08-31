"""
traffic_monitor.py  —  Module C1: Interface Traffic Monitor

Samples the OS-reported cumulative byte/packet counters for a network
interface twice, a fixed interval apart, and converts the *difference*
between the two samples into an instantaneous throughput figure. A single
reading of the cumulative counters is not useful on its own — it is the
delta between two points in time that gives a rate.
"""

import time
import psutil


def list_interfaces():
    """Return the names of all interfaces the OS knows about."""
    return list(psutil.net_if_stats().keys())


def _get_counters(interface_name):
    all_counters = psutil.net_io_counters(pernic=True)
    if interface_name not in all_counters:
        raise ValueError(
            f"Interface '{interface_name}' not found. "
            f"Available interfaces: {list(all_counters.keys())}"
        )
    return all_counters[interface_name]


def monitor_interface(interface_name, interval=1.0, duration=None, on_sample=None):
    """
    Continuously print live upload/download throughput for `interface_name`.

    Args:
        interface_name: name of the NIC to watch (e.g. "Wi-Fi", "Ethernet").
        interval: seconds between samples. A very small interval (e.g. 0.01s)
            makes the byte delta tiny relative to OS counter update granularity
            and to timing jitter from Python's own scheduling, which makes the
            computed rate noisy/inaccurate — that's why 0.5-2s is used in practice.
        duration: stop automatically after this many seconds (None = run until Ctrl+C).
        on_sample: optional callback(sent_kbps, recv_kbps) — used by the history
            logger (E3) to record samples without duplicating this loop.

    Returns: None. Prints a continuously refreshing line to the console.
    """
    prev = _get_counters(interface_name)
    start_time = time.time()

    print(f"Monitoring interface '{interface_name}' (Ctrl+C to stop)\n")
    try:
        while True:
            time.sleep(interval)
            curr = _get_counters(interface_name)

            sent_bytes_delta = curr.bytes_sent - prev.bytes_sent
            recv_bytes_delta = curr.bytes_recv - prev.bytes_recv

            # bytes -> bits -> kilobits, divided by the real elapsed time
            sent_kbps = (sent_bytes_delta * 8) / 1000 / interval
            recv_kbps = (recv_bytes_delta * 8) / 1000 / interval

            print(
                f"\rUp: {sent_kbps:9.2f} Kbps   Down: {recv_kbps:9.2f} Kbps   "
                f"(lifetime: sent {curr.bytes_sent / 1e6:.1f} MB, "
                f"recv {curr.bytes_recv / 1e6:.1f} MB)   ",
                end="", flush=True,
            )

            if on_sample:
                on_sample(sent_kbps, recv_kbps)

            prev = curr
            if duration is not None and (time.time() - start_time) >= duration:
                print()
                break
    except KeyboardInterrupt:
        print("\nStopped by user.")
