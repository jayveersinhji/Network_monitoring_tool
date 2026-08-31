"""
traffic_composition.py  —  Module C4: Traffic Composition Analyser

Captures a configurable number of packets (or captures for a configurable
duration) on the chosen interface, then summarises the capture as:
  1. a protocol-wise breakdown (packet count and byte count)
  2. a "top talkers" list of the busiest source/destination IPs

Requires scapy, and on Windows also requires Npcap to be installed
(https://npcap.com/#download) — install it with the
"WinPcap API-compatible mode" option checked. This module must also be run
as Administrator on Windows / with sudo on Linux, because packet capture
needs elevated privileges.
"""

from collections import Counter

try:
    from scapy.all import sniff, IP, TCP, UDP, ICMP, ARP, DNS
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False


def _classify(packet):
    """Return a short protocol label for one captured packet."""
    if packet.haslayer(ARP):
        return "ARP"
    if packet.haslayer(DNS):
        return "DNS"
    if packet.haslayer(TCP):
        sport = packet[TCP].sport
        dport = packet[TCP].dport
        if 80 in (sport, dport):
            return "HTTP"
        if 443 in (sport, dport):
            return "HTTPS"
        return "TCP"
    if packet.haslayer(UDP):
        return "UDP"
    if packet.haslayer(ICMP):
        return "ICMP"
    return "Other"


def capture_and_analyse(interface_name, packet_count=200, duration=None):
    """
    Capture packets on `interface_name` and return a summary dict:
      {
        "protocol_counts": {proto: packet_count, ...},
        "protocol_bytes":  {proto: total_bytes, ...},
        "top_talkers": [(ip, packet_count), ...]   # sorted, busiest first
      }

    Exactly one of packet_count / duration should be set; if both are given,
    packet_count takes priority (matches scapy's own sniff() precedence).
    """
    if not SCAPY_AVAILABLE:
        raise RuntimeError(
            "scapy is not installed, or Npcap is missing on Windows. "
            "Run: pip install scapy   and install Npcap from https://npcap.com/#download"
        )

    sniff_kwargs = {"iface": interface_name, "store": True}
    if packet_count:
        sniff_kwargs["count"] = packet_count
    elif duration:
        sniff_kwargs["timeout"] = duration

    print(f"Capturing on '{interface_name}' "
          f"({'%d packets' % packet_count if packet_count else '%ds' % duration})...")
    packets = sniff(**sniff_kwargs)
    print(f"Captured {len(packets)} packets. Analysing...")

    protocol_counts = Counter()
    protocol_bytes = Counter()
    source_counts = Counter()
    destination_counts = Counter()

    for pkt in packets:
        proto = _classify(pkt)
        size = len(pkt)
        protocol_counts[proto] += 1
        protocol_bytes[proto] += size

        if pkt.haslayer(IP):
            source_counts[pkt[IP].src] += 1
            destination_counts[pkt[IP].dst] += 1

    return {
        "protocol_counts": dict(protocol_counts),
        "protocol_bytes": dict(protocol_bytes),
        "top_sources": source_counts.most_common(10),
        "top_destinations": destination_counts.most_common(10),
        "total_packets": len(packets),
    }


def print_summary(summary):
    print(f"\nTotal packets captured: {summary['total_packets']}\n")

    print(f"{'Protocol':<10}{'Packets':>10}{'Bytes':>12}")
    print("-" * 32)
    for proto, count in sorted(summary["protocol_counts"].items(), key=lambda x: -x[1]):
        b = summary["protocol_bytes"].get(proto, 0)
        print(f"{proto:<10}{count:>10}{b:>12}")

    print(f"\nTop source IPs (busiest senders):")
    print(f"{'IP Address':<18}{'Packets'}")
    print("-" * 28)
    for ip, count in summary["top_sources"]:
        print(f"{ip:<18}{count}")

    print(f"\nTop destination IPs (busiest receivers):")
    print(f"{'IP Address':<18}{'Packets'}")
    print("-" * 28)
    for ip, count in summary["top_destinations"]:
        print(f"{ip:<18}{count}")
