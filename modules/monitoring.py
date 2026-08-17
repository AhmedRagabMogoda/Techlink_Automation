"""
=============================================================================
TechLink Solutions – Network Monitoring Module
=============================================================================
Checks all WAN links every cycle using simulated ICMP pings.

How it works:
  1. For each WAN link, check if both ends are "up" in NetworkState.
  2. Run a simulated ping from the source IP to the destination IP.
  3. A ping succeeds only if the link is up AND both devices are configured.
  4. Return a list of any links that are DOWN so the failover module can act.

Primary links (cost 10) simulate ~5 ms latency.
Backup links (cost 100) simulate ~30 ms latency.
=============================================================================
"""

import logging
import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import List

from config.device_config import CONNECTIVITY_CHECKS
from modules.network_state import NetworkState

logger = logging.getLogger("techlink")


@dataclass
class PingResult:
    src_device: str
    src_ip:     str
    dst_device: str
    dst_ip:     str
    link_id:    str
    success:    bool
    latency_ms: float
    timestamp:  str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


def ping_simulate(state: NetworkState,
                  src_device: str, src_ip: str,
                  dst_device: str, dst_ip: str,
                  link_id: str) -> PingResult:
    """
    Simulate an ICMP echo request.
    A ping succeeds when:
      - Both devices are configured (provisioned)
      - The WAN link between them is physically up
    """
    link    = state.get_wan_link(link_id)
    link_up = state.is_link_up(link_id) if link else False
    both_configured = (src_device in state.configured and
                       dst_device in state.configured)
    success = link_up and both_configured

    if success:
        # Primary links have lower latency than backup links
        base_ms  = 5.0 if (link and link["ospf_cost"] <= 10) else 30.0
        latency  = round(base_ms + random.uniform(-1.0, 4.0), 2)
    else:
        latency = 0.0

    return PingResult(src_device=src_device, src_ip=src_ip,
                      dst_device=dst_device, dst_ip=dst_ip,
                      link_id=link_id, success=success, latency_ms=latency)


class NetworkMonitor:
    """Runs connectivity checks on all WAN links every monitoring cycle."""

    def __init__(self, state: NetworkState):
        self.state          = state
        self._cycle         = 0
        self._failed_links  = []
        self._check_history = []
        self._ping_history  = []

    def check_all_links(self) -> List[str]:
        """
        Run one monitoring cycle.
        Returns a list of link IDs that are currently DOWN.
        """
        self._cycle += 1
        logger.info("")
        logger.info("─" * 65)
        logger.info("MONITORING CYCLE #%02d  –  %s",
                    self._cycle, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        logger.info("─" * 65)

        self._failed_links = []
        self._check_wan_links()
        self._check_connectivity()

        if self._failed_links:
            logger.warning("[MONITOR] ⚠  Failed links: %s",
                           ", ".join(self._failed_links))
        else:
            logger.info("[MONITOR] ✓  All links operational")

        return list(self._failed_links)

    def _check_wan_links(self):
        """Check physical status of each WAN link."""
        logger.info("[MONITOR] WAN Link Status:")
        for link in self.state.wan_links:
            lid  = link["link_id"]
            up   = self.state.is_link_up(lid)
            kind = "PRIMARY" if link["link_type"] == "wan_primary" else "BACKUP "
            flag = "UP  ✓" if up else "DOWN ✗"
            logger.info("[MONITOR]   %-8s [%-7s]  %-48s  %s",
                        lid, kind, link["description"], flag)
            self._check_history.append({"link_id": lid, "status": "UP" if up else "DOWN"})
            if not up:
                self._failed_links.append(lid)

    def _check_connectivity(self):
        """Run simulated ICMP pings for all defined endpoint pairs."""
        logger.info("[MONITOR] End-to-End Ping Check:")
        logger.info("[MONITOR]   %-8s  %-20s → %-20s  %-6s  %s",
                    "Link", "Source", "Destination", "Status", "Latency")
        logger.info("[MONITOR]   %s", "-" * 70)

        for chk in CONNECTIVITY_CHECKS:
            r = ping_simulate(self.state,
                              chk["src_device"], chk["src_ip"],
                              chk["dst_device"], chk["dst_ip"],
                              chk["link"])
            self._ping_history.append(r)
            if r.success:
                status = f"OK     {r.latency_ms} ms"
                flag   = "✓"
            else:
                status = "FAILED (timeout)"
                flag   = "✗"
            logger.info("[MONITOR]   %-8s  %-20s → %-20s  %s  %s",
                        r.link_id,
                        f"{r.src_device}({r.src_ip})",
                        f"{r.dst_device}({r.dst_ip})",
                        flag, status)

    def get_failed_links(self) -> List[str]:
        return list(self._failed_links)

    def get_failed_primary_links(self) -> List[str]:
        """Return only primary WAN links that are currently down."""
        return [lid for lid in self._failed_links
                if any(lnk["link_id"] == lid and lnk["link_type"] == "wan_primary"
                       for lnk in self.state.wan_links)]
    '''
    result = []
    for lid in self._failed_links:
        for lnk in self.state.wan_links:
             if (lnk["link_id"] == lid and lnk["link_type"] == "wan_primary"):
                 result.append(lid)
                 break
    return result
    '''

    def print_summary(self):
        total_pings  = len(self._ping_history)
        ok_pings     = sum(1 for p in self._ping_history if p.success)
        avg_latency  = (sum(p.latency_ms for p in self._ping_history if p.success)
                        / max(ok_pings, 1))
        logger.info("─" * 65)
        logger.info("MONITORING SUMMARY")
        logger.info("─" * 65)
        logger.info("  Cycles run       : %d", self._cycle)
        logger.info("  Pings sent       : %d", total_pings)
        logger.info("  Pings OK         : %d", ok_pings)
        logger.info("  Pings failed     : %d", total_pings - ok_pings)
        logger.info("  Avg latency (OK) : %.2f ms", avg_latency)
        logger.info("─" * 65)
