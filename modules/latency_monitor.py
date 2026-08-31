"""
latency_monitor.py  —  Module C3: Reachability and Latency Monitor

Periodically pings a configurable set of targets and keeps a sliding window
of recent RTT samples per target, from which min/avg/max RTT, jitter and
packet-loss percentage are computed and displayed as a live table.
"""

import socket
import time
import statistics
from collections import deque

from . import net_utils


class TargetStats:
    """Sliding-window RTT/loss tracker for a single ping target."""

    def __init__(self, name, address, window_size=20):
        self.name = name
        self.address = address
        self.window_size = window_size
        self.rtt_samples = deque(maxlen=window_size)   # only successful pings
        self.recent_results = deque(maxlen=window_size)  # True/False per attempt
        self.up = False

    def record(self, alive, rtt_ms):
        self.up = alive
        self.recent_results.append(alive)
        if alive and rtt_ms is not None:
            self.rtt_samples.append(rtt_ms)

    @property
    def loss_percent(self):
        if not self.recent_results:
            return 0.0
        failed = sum(1 for r in self.recent_results if not r)
        return 100.0 * failed / len(self.recent_results)

    @property
    def min_rtt(self):
        return min(self.rtt_samples) if self.rtt_samples else None

    @property
    def max_rtt(self):
        return max(self.rtt_samples) if self.rtt_samples else None

    @property
    def avg_rtt(self):
        return statistics.mean(self.rtt_samples) if self.rtt_samples else None

    @property
    def jitter(self):
        # Mean absolute difference between consecutive RTT samples.
        if len(self.rtt_samples) < 2:
            return None
        samples = list(self.rtt_samples)
        diffs = [abs(samples[i] - samples[i - 1]) for i in range(1, len(samples))]
        return statistics.mean(diffs)


def resolve_targets(target_dict):
    """
    Turn the config PING_TARGETS dict into a resolved {name: address} dict,
    replacing the "AUTO" gateway placeholder with the real gateway IP.
    """
    resolved = {}
    for name, address in target_dict.items():
        if address == "AUTO":
            gw = net_utils.get_default_gateway()
            if gw:
                resolved[name] = gw
        else:
            resolved[name] = address
    return resolved


def monitor_latency(target_dict, interval=1.0, window_size=20, duration=None):
    """
    Ping every resolved target once per `interval` seconds and print a live
    table of RTT stats and packet loss until Ctrl+C or `duration` elapses.
    """
    targets = resolve_targets(target_dict)
    if not targets:
        print("No valid targets to monitor (gateway auto-detection may have failed).")
        return

    stats = {name: TargetStats(name, addr, window_size) for name, addr in targets.items()}
    start_time = time.time()

    try:
        while True:
            for name, addr in targets.items():
                alive, rtt = net_utils.ping_once(addr, timeout_ms=1000)
                stats[name].record(alive, rtt)

            _print_table(stats)

            if duration is not None and (time.time() - start_time) >= duration:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped by user.")


def _print_table(stats):
    print("\033c", end="")  # clear screen for a "live" feel (works in most terminals)

    # Screen gets wiped above, so reprint identity/date info each refresh —
    # every screenshot needs hostname, IP range and date/time visible.
    try:
        ip, iface = net_utils.get_local_ip_and_interface()
    except Exception:
        ip, iface = "unknown", "unknown"
    print(f"Host: {socket.gethostname()}   IP: {ip} ({iface})   "
          f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

    print(f"{'Target':<26}{'Status':<8}{'Min':>8}{'Avg':>8}{'Max':>8}{'Jitter':>9}{'Loss%':>8}")
    print("-" * 75)
    for s in stats.values():
        status = "UP" if s.up else "DOWN"
        fmt = lambda v: f"{v:.1f}" if v is not None else "-"
        print(
            f"{s.name:<26}{status:<8}{fmt(s.min_rtt):>8}{fmt(s.avg_rtt):>8}"
            f"{fmt(s.max_rtt):>8}{fmt(s.jitter):>9}{s.loss_percent:>7.1f}%"
        )
