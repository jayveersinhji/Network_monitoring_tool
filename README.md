<<<<<<< HEAD
# Network Monitoring Tool

GEC Bhavnagar — Computer Networks (BE05000171) — PBL Activity 1 / Micro Project
Built and tested on **Windows**.

## What it does
A Python command-line tool that monitors your own machine's network:
- **C1** Interface throughput monitor (live Up/Down Kbps)
- **C2** Local subnet host discovery (ping sweep + MAC + hostname)
- **C3** Reachability & latency monitor (RTT, jitter, packet loss for gateway/DNS/website)
- **C4** Traffic composition analyser (protocol breakdown + top talkers from a live packet capture)
- **E7** Path trace utility (custom traceroute implementation using raw ICMP + TTL)
- **E3** Historical logging (CSV) and charting (matplotlib PNG)

## Requirements
- Python 3.10+ (any Python 3 should work)
- Libraries: see `requirements.txt` — `psutil`, `scapy`, `matplotlib`
- **Npcap** (Windows only, required for packet capture used by C4):
  download from https://npcap.com/#download and install with
  "Install Npcap in WinPcap API-compatible Mode" checked.
- Modules C4 (packet capture) and E7 (raw-socket traceroute) need
  **Administrator privileges**. Run your terminal/PowerShell "as Administrator"
  before using those two options.

## Install
```
pip install -r requirements.txt
```

## Run
```
python main.py
```
This opens an interactive menu (options 1–8). You can also run a single
module directly, e.g.:
```
python main.py --module discover
python main.py --module traceroute --target 8.8.8.8
python main.py --module log --duration 120
python main.py --module chart
```

## Suggested demo order for screenshots
1. `list-interfaces` — confirm the interface name being used
2. `traffic` — let it run ~10s, screenshot the live Up/Down readings
3. `discover` — screenshot the discovered device table
4. `latency` — let it run a few rounds, screenshot the RTT/jitter/loss table
5. `capture` — run as Administrator, screenshot the protocol breakdown
6. `traceroute` — run as Administrator, screenshot the hop-by-hop output
7. `log` then `chart` — screenshot the generated `history_chart.png`

## Notes / limitations
- Host discovery relies on ICMP ping + the OS ARP cache; devices that block
  ICMP or have already timed out of the ARP cache may be missed (this is
  discussed in the report's Q3 answer).
- Traceroute and packet capture require elevated privileges on Windows.
- All targets, intervals and file paths are configurable in `config.py` —
  nothing is hard-coded inside the modules themselves.
=======
# Network_monitoring_tool
problem-based leaning activity for computer networking 
>>>>>>> 2fdad1d0b05124502208dd26d18dd8168232fef4
