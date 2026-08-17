"""
=============================================================================
TechLink Solutions – Network State Manager
=============================================================================
Tracks the live state of the simulated network:
  • Interface up/down status
  • Routing tables (per router)
  • OSPF neighbour relationships (simple, single area)
  • Audit log of every state change

All modules share one NetworkState instance so the simulation stays consistent.
=============================================================================
"""

import copy
import logging
from datetime import datetime
from typing import Dict, List, Optional

from config.device_config import NETWORK_DEVICES, INITIAL_ROUTING_TABLES, WAN_LINKS

logger = logging.getLogger("techlink")


class NetworkState:
    """Central state store for the TechLink simulated network."""

    def __init__(self):
        self.devices         = copy.deepcopy(NETWORK_DEVICES)
        self.routing_tables  = copy.deepcopy(INITIAL_ROUTING_TABLES)
        self.wan_links       = copy.deepcopy(WAN_LINKS)
        self.configured      = set()          # devices that have been initialised
        self.events: List    = []             # audit trail
        self.ospf_neighbours: Dict = {}       # hostname -> set of neighbour hostnames
        self._build_ospf_neighbours()

    # ------------------------------------------------------------------
    # INTERFACE STATUS
    # ------------------------------------------------------------------

    def get_interface_status(self, hostname: str, interface: str) -> Optional[str]:
        """Return 'up' or 'down', or None if not found."""
        try:
            return self.devices[hostname]["interfaces"][interface]["status"]
        except KeyError:
            return None

    def set_interface_status(self, hostname: str, interface: str, status: str) -> bool:
        """
        Change an interface to 'up' or 'down'.
        Returns True if the status actually changed.
        """
        if status not in ("up", "down"):
            raise ValueError(f"status must be 'up' or 'down', got {status!r}")
        try:
            iface = self.devices[hostname]["interfaces"][interface]
        except KeyError:
            logger.warning("Interface not found: %s / %s", hostname, interface)
            return False

        if iface["status"] == status:
            return False  # no change

        iface["status"] = status
        self._log_event("INTERFACE_CHANGE", hostname,
                        f"{interface}: {status.upper()}")
        return True

    def get_all_interfaces(self, hostname: str) -> dict:
        return self.devices.get(hostname, {}).get("interfaces", {})

    # ------------------------------------------------------------------
    # ROUTING TABLE
    # ------------------------------------------------------------------

    def get_routing_table(self, hostname: str) -> dict:
        return self.routing_tables.get(hostname, {})

    def update_route(self, hostname: str, prefix: str, entry: dict):
        """Add or replace a route in the routing table."""
        self.routing_tables.setdefault(hostname, {})[prefix] = entry
        self._log_event("ROUTE_UPDATE", hostname,
                        f"{prefix} via {entry.get('next_hop')} "
                        f"({entry.get('via')}, cost {entry.get('cost')})")

    def print_routing_table(self, hostname: str):
        rt = self.get_routing_table(hostname)
        if not rt:
            logger.info("[RIB] %s – empty", hostname)
            return
        logger.info("[RIB] %-10s  %-22s  %-18s  %-28s  %-5s  %s",
                    "Device", "Prefix", "Next-Hop", "Interface", "Cost", "Type")
        logger.info("[RIB] %s", "-" * 95)
        for prefix, e in sorted(rt.items()):
            logger.info("[RIB] %-10s  %-22s  %-18s  %-28s  %-5s  %s",
                        hostname, prefix,
                        e.get("next_hop", "-"), e.get("via", "-"),
                        e.get("cost", "-"), e.get("type", "-"))

    # ------------------------------------------------------------------
    # OSPF NEIGHBOURS  (single area – track by device name)
    # ------------------------------------------------------------------

    def _build_ospf_neighbours(self):
        """Populate the OSPF neighbour table from WAN links where both ends are up."""
        for link in self.wan_links:
            da, ia = link["device_a"], link["iface_a"]
            db, ib = link["device_b"], link["iface_b"]
            if (self.get_interface_status(da, ia) == "up" and
                    self.get_interface_status(db, ib) == "up"):
                self.ospf_neighbours.setdefault(da, set()).add(db)
                self.ospf_neighbours.setdefault(db, set()).add(da)

    def drop_ospf_neighbour(self, device_a: str, device_b: str):
        """Remove OSPF neighbour relationship (link failed)."""
        self.ospf_neighbours.get(device_a, set()).discard(device_b)
        self.ospf_neighbours.get(device_b, set()).discard(device_a)
        self._log_event("OSPF_NEIGHBOUR_DOWN", f"{device_a}↔{device_b}",
                        "Neighbour relationship removed")

    def restore_ospf_neighbour(self, device_a: str, device_b: str):
        """Restore OSPF neighbour relationship (link recovered)."""
        self.ospf_neighbours.setdefault(device_a, set()).add(device_b)
        self.ospf_neighbours.setdefault(device_b, set()).add(device_a)
        self._log_event("OSPF_NEIGHBOUR_UP", f"{device_a}↔{device_b}",
                        "Neighbour relationship restored")

    def print_ospf_neighbours(self):
        logger.info("[OSPF] Neighbour table (Area 0):")
        for device, neighbours in self.ospf_neighbours.items():
            for n in neighbours:
                logger.info("[OSPF]   %-10s  <-->  %-10s  State: FULL", device, n)

    # ------------------------------------------------------------------
    # WAN LINK HELPERS
    # ------------------------------------------------------------------

    def get_wan_link(self, link_id: str) -> Optional[dict]:
        for link in self.wan_links:
            if link["link_id"] == link_id:
                return link
        return None

    def is_link_up(self, link_id: str) -> bool:
        """Return True if both endpoints of a WAN link are up."""
        link = self.get_wan_link(link_id)
        if not link:
            return False
        return (self.get_interface_status(link["device_a"], link["iface_a"]) == "up" and
                self.get_interface_status(link["device_b"], link["iface_b"]) == "up")

    # ------------------------------------------------------------------
    # AUDIT LOG
    # ------------------------------------------------------------------

    def _log_event(self, event_type: str, device: str, detail: str):
        self.events.append({
            "timestamp":  datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": event_type,
            "device":     device,
            "detail":     detail,
        })

    def print_event_log(self):
        logger.info("=" * 75)
        logger.info("AUDIT LOG")
        logger.info("=" * 75)
        for ev in self.events:
            logger.info("[%s]  %-30s  %-22s  %s",
                        ev["timestamp"], ev["event_type"],
                        ev["device"], ev["detail"])
        logger.info("=" * 75)

    # ------------------------------------------------------------------
    # SUMMARY
    # ------------------------------------------------------------------

    def print_network_summary(self):
        logger.info("=" * 65)
        logger.info("NETWORK SUMMARY")
        logger.info("=" * 65)
        for hostname, dev in self.devices.items():
            up   = sum(1 for i in dev["interfaces"].values() if i["status"] == "up")
            down = sum(1 for i in dev["interfaces"].values() if i["status"] == "down")
            flag = "✓ OK" if down == 0 else f"✗ DEGRADED ({down} iface down)"
            logger.info("  %-10s  [%-9s]  UP=%d DOWN=%d  %s",
                        hostname, dev["device_type"].upper(), up, down, flag)
        logger.info("-" * 65)
        for link in self.wan_links:
            state = "UP  " if self.is_link_up(link["link_id"]) else "DOWN"
            logger.info("  %-8s  [%s]  %s", link["link_id"], state, link["description"])
        logger.info("=" * 65)
