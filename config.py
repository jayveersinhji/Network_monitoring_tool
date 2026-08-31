"""
config.py
---------
Central place for every value that the assignment says must NOT be hard-coded
inside the actual modules (interface name, subnet, targets, etc.).

Edit the values below, or override the important ones from the command line
when you run main.py (see README.md).
"""

# ---------------------------------------------------------------------------
# C1 - Interface Traffic Monitor
# ---------------------------------------------------------------------------
# Leave as None to auto-detect the interface currently used for internet traffic.
INTERFACE_NAME = None
TRAFFIC_SAMPLE_INTERVAL = 1.0          # seconds between throughput samples

# ---------------------------------------------------------------------------
# C2 - Local Subnet Host Discovery
# ---------------------------------------------------------------------------
SCAN_MAX_WORKERS = 60                  # parallel ping threads during the sweep

# ---------------------------------------------------------------------------
# C3 - Reachability and Latency Monitor
# ---------------------------------------------------------------------------
# "Gateway" is resolved automatically at runtime; add/edit the others freely.
PING_TARGETS = {
    "Gateway": "AUTO",
    "Public DNS (Google)": "8.8.8.8",
    "Website (example.com)": "example.com",
}
PING_INTERVAL = 1.0                    # seconds between rounds of pings
PING_WINDOW_SIZE = 20                  # how many recent RTTs to keep per target

# ---------------------------------------------------------------------------
# C4 - Traffic Composition Analyser
# ---------------------------------------------------------------------------
CAPTURE_PACKET_COUNT = 200             # set to None to use CAPTURE_DURATION instead
CAPTURE_DURATION = None                # seconds, only used if CAPTURE_PACKET_COUNT is None

# ---------------------------------------------------------------------------
# E7 - Path Trace Utility (traceroute)
# ---------------------------------------------------------------------------
TRACEROUTE_MAX_HOPS = 30
TRACEROUTE_TIMEOUT = 2.0               # seconds to wait for each hop's reply

# ---------------------------------------------------------------------------
# E3 - Historical Logging and Charting
# ---------------------------------------------------------------------------
HISTORY_CSV_FILE = "history.csv"
HISTORY_LOG_INTERVAL = 2.0             # seconds between logged samples
HISTORY_LOG_DURATION = 60              # default total seconds to log for
