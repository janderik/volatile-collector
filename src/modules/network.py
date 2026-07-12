"""Network State Collection Module - Capture network connections, routing, and configuration."""

import platform
import socket
from typing import Any, Dict, List

from src.collector import CollectionResult


class NetworkCollector:
    """Collects volatile network state data from the system."""

    def __init__(self):
        self.system = platform.system()

    def collect(self) -> CollectionResult:
        result = CollectionResult("network")

        self._collect_connections(result)
        self._collect_interfaces(result)
        self._collect_dns_cache(result)
        self._collect_routing_table(result)
        self._collect_arp_cache(result)

        return result

    def _collect_connections(self, result: CollectionResult):
        """Collect active network connections."""
        connections = []
        try:
            import psutil
            for conn in psutil.net_connections(kind="inet"):
                connections.append({
                    "fd": conn.fd,
                    "family": str(conn.family),
                    "type": str(conn.type),
                    "laddr": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else None,
                    "raddr": f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else None,
                    "status": conn.status,
                    "pid": conn.pid,
                })
        except ImportError:
            connections = self._collect_connections_fallback()

        result.set_data("connections", connections)
        result.set_data("connection_count", len(connections))

    def _collect_connections_fallback(self) -> List[Dict]:
        """Fallback connection collection using netstat/ss equivalent."""
        connections = []
        try:
            if self.system == "Linux":
                with open("/proc/net/tcp") as f:
                    for line in f.readlines()[1:]:
                        parts = line.split()
                        if len(parts) >= 10:
                            local = self._decode_addr(parts[1])
                            remote = self._decode_addr(parts[2])
                            connections.append({
                                "local_address": local,
                                "remote_address": remote,
                                "state": self._tcp_state(int(parts[3])),
                            })

                try:
                    with open("/proc/net/tcp6") as f:
                        for line in f.readlines()[1:]:
                            parts = line.split()
                            if len(parts) >= 10:
                                local = self._decode_addr(parts[1])
                                remote = self._decode_addr(parts[2])
                                connections.append({
                                    "local_address": local,
                                    "remote_address": remote,
                                    "state": self._tcp_state(int(parts[3])),
                                })
                except FileNotFoundError:
                    pass
        except Exception as e:
            connections.append({"error": str(e)})

        return connections

    def _collect_interfaces(self, result: CollectionResult):
        """Collect network interface information."""
        interfaces = []
        try:
            import psutil
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()

            for name, addr_list in addrs.items():
                iface = {"name": name, "addresses": []}
                for addr in addr_list:
                    iface["addresses"].append({
                        "family": str(addr.family),
                        "address": addr.address,
                        "netmask": addr.netmask,
                        "broadcast": addr.broadcast,
                    })
                if name in stats:
                    iface["stats"] = {
                        "is_up": stats[name].isup,
                        "speed": stats[name].speed,
                        "mtu": stats[name].mtu,
                    }
                interfaces.append(iface)
        except ImportError:
            interfaces = self._collect_interfaces_fallback()

        result.set_data("interfaces", interfaces)

    def _collect_interfaces_fallback(self) -> List[Dict]:
        """Fallback interface collection."""
        interfaces = []
        try:
            if self.system == "Linux":
                with open("/proc/net/dev") as f:
                    for line in f.readlines()[2:]:
                        parts = line.split(":")
                        if len(parts) == 2:
                            name = parts[0].strip()
                            stats = parts[1].split()
                            interfaces.append({
                                "name": name,
                                "rx_bytes": int(stats[0]) if len(stats) > 0 else 0,
                                "tx_bytes": int(stats[8]) if len(stats) > 8 else 0,
                            })
        except Exception:
            pass
        return interfaces

    def _collect_dns_cache(self, result: CollectionResult):
        """Collect DNS cache information."""
        dns_info = {}
        try:
            if self.system == "Linux":
                try:
                    with open("/etc/resolv.conf") as f:
                        dns_info["resolv_conf"] = f.read()
                except FileNotFoundError:
                    pass

                try:
                    with open("/etc/hosts") as f:
                        dns_info["hosts_file"] = f.read()
                except FileNotFoundError:
                    pass

            elif self.system == "Windows":
                try:
                    import subprocess
                    output = subprocess.check_output(["ipconfig", "/displaydns"], text=True)
                    dns_info["dns_cache"] = output[:5000]
                except Exception:
                    pass

        except Exception as e:
            dns_info["error"] = str(e)

        result.set_data("dns", dns_info)

    def _collect_routing_table(self, result: CollectionResult):
        """Collect the system routing table."""
        routes = []
        try:
            if self.system == "Linux":
                with open("/proc/net/route") as f:
                    for line in f.readlines()[1:]:
                        parts = line.split()
                        if len(parts) >= 8:
                            routes.append({
                                "interface": parts[0],
                                "destination": self._hex_to_ip(parts[1]),
                                "gateway": self._hex_to_ip(parts[2]),
                                "flags": int(parts[3], 16),
                                "metric": int(parts[4]),
                            })

                with open("/proc/net/route") as f:
                    result.set_data("route_raw", f.read())

        except Exception as e:
            routes.append({"error": str(e)})

        result.set_data("routes", routes)

    def _collect_arp_cache(self, result: CollectionResult):
        """Collect the ARP cache."""
        arp_entries = []
        try:
            if self.system == "Linux":
                with open("/proc/net/arp") as f:
                    for line in f.readlines()[1:]:
                        parts = line.split()
                        if len(parts) >= 6:
                            arp_entries.append({
                                "ip_address": parts[0],
                                "mac_address": parts[3],
                                "interface": parts[5],
                            })
        except Exception as e:
            arp_entries.append({"error": str(e)})

        result.set_data("arp_cache", arp_entries)

    def _decode_addr(self, hex_addr: str) -> str:
        """Decode hex-encoded address from /proc/net/tcp."""
        try:
            ip_hex = hex_addr[:8]
            port_hex = hex_addr[9:]
            ip_int = int(ip_hex, 16)
            port = int(port_hex, 16)
            ip = socket.inet_ntoa(struct.pack("<I", ip_int))
            return f"{ip}:{port}"
        except (ValueError, struct.error):
            return hex_addr

    def _hex_to_ip(self, hex_str: str) -> str:
        """Convert hex IP address to dotted notation."""
        try:
            ip_int = int(hex_str, 16)
            return socket.inet_ntoa(struct.pack("<I", ip_int))
        except (ValueError, struct.error):
            return hex_str

    def _tcp_state(self, state: int) -> str:
        """Map TCP state number to name."""
        states = {
            1: "ESTABLISHED", 2: "SYN_SENT", 3: "SYN_RECV",
            4: "FIN_WAIT1", 5: "FIN_WAIT2", 6: "TIME_WAIT",
            7: "CLOSE", 8: "CLOSE_WAIT", 9: "LAST_ACK",
            10: "LISTEN", 11: "CLOSING",
        }
        return states.get(state, f"UNKNOWN({state})")
