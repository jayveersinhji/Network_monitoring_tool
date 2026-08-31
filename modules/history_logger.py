"""
history_logger.py  —  Module E3: Historical Logging and Charting

Persists periodic throughput and RTT measurements to a CSV file, and
generates a time-series chart from that stored history (never drawn by
hand — matplotlib reads the CSV and plots it).
"""

import csv
import os
import time
import psutil

from . import net_utils


def _get_counters(interface_name):
    return psutil.net_io_counters(pernic=True)[interface_name]


def log_history(interface_name, gateway_ip, csv_path, interval=2.0, duration=60):
    """
    Every `interval` seconds, record a timestamp, throughput (Kbps up/down)
    and gateway RTT (ms) to `csv_path`, for `duration` seconds total.
    """
    file_exists = os.path.exists(csv_path)
    prev_counters = _get_counters(interface_name)
    start_time = time.time()

    with open(csv_path, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "elapsed_s", "up_kbps", "down_kbps", "gateway_rtt_ms"])

        print(f"Logging to {csv_path} every {interval}s for {duration}s (Ctrl+C to stop early)...")
        try:
            while True:
                time.sleep(interval)
                curr_counters = _get_counters(interface_name)

                sent_delta = curr_counters.bytes_sent - prev_counters.bytes_sent
                recv_delta = curr_counters.bytes_recv - prev_counters.bytes_recv
                up_kbps = (sent_delta * 8) / 1000 / interval
                down_kbps = (recv_delta * 8) / 1000 / interval
                prev_counters = curr_counters

                _alive, rtt = net_utils.ping_once(gateway_ip, timeout_ms=1000)

                elapsed = time.time() - start_time
                row = [time.strftime("%Y-%m-%d %H:%M:%S"), round(elapsed, 1),
                       round(up_kbps, 2), round(down_kbps, 2),
                       round(rtt, 1) if rtt is not None else ""]
                writer.writerow(row)
                f.flush()
                print(f"[{row[0]}] up={row[2]}Kbps down={row[3]}Kbps rtt={row[4]}ms")

                if elapsed >= duration:
                    break
        except KeyboardInterrupt:
            print("\nLogging stopped by user.")

    print(f"Done. {csv_path} is ready for charting.")


def plot_history(csv_path, output_image="history_chart.png"):
    """
    Read `csv_path` (written by log_history) and produce a PNG chart with
    throughput and gateway RTT plotted against elapsed time.
    """
    import matplotlib
    matplotlib.use("Agg")  # write straight to a file, no GUI window needed
    import matplotlib.pyplot as plt

    elapsed, up, down, rtt = [], [], [], []
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            elapsed.append(float(row["elapsed_s"]))
            up.append(float(row["up_kbps"]))
            down.append(float(row["down_kbps"]))
            rtt.append(float(row["gateway_rtt_ms"]) if row["gateway_rtt_ms"] else None)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)

    ax1.plot(elapsed, up, label="Upload (Kbps)")
    ax1.plot(elapsed, down, label="Download (Kbps)")
    ax1.set_ylabel("Kbps")
    ax1.set_title("Throughput over time")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    ax2.plot(elapsed, rtt, color="tab:red", label="Gateway RTT (ms)")
    ax2.set_xlabel("Elapsed time (s)")
    ax2.set_ylabel("ms")
    ax2.set_title("Gateway latency over time")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(output_image, dpi=150)
    print(f"Chart saved to {output_image}")
