#!/usr/bin/env python3
"""
=============================================================================
TechLink Solutions – Network Automation System
=============================================================================
Automates the TechLink 3-branch enterprise WAN:
  HQ (Cairo)  •  Branch-1 (Alexandria)  •  Branch-2 (Giza)

Design:
  - OSPF Single Area 0 on all devices
  - Primary WAN links: OSPF cost 10  (always preferred)
  - Backup WAN links:  OSPF cost 100 (used only on failure)
  - 2 VLANs per site: VLAN 10 MGMT, VLAN 20 USERS

Four automation phases:
  1. Configure  – push initial config to all 6 devices
  2. Monitor    – verify all WAN links are up (baseline check)
  3. Failover   – simulate primary link failure and auto-recover
  4. Recovery   – restore primary link, verify normal operation

Usage:
  python main.py
=============================================================================
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(__file__))

from modules.logger_setup   import setup_logger
from modules.network_state  import NetworkState
from modules.initial_config import InitialConfigurator
from modules.monitoring     import NetworkMonitor
from modules.failover       import FailoverManager

BANNER = """
╔═══════════════════════════════════════════════════════════════╗
║        TechLink Solutions – Network Automation System         ║
║     HQ Cairo  │  Branch-1 Alexandria  │  Branch-2 Giza        ║
║            OSPF Single Area 0  │  Dual WAN Redundancy         ║
╚═══════════════════════════════════════════════════════════════╝
"""


def main():
    logger = setup_logger()
    logger.info(BANNER)

    state   = NetworkState()
    monitor = NetworkMonitor(state)
    fo      = FailoverManager(state)

    # ── OSPF neighbours before configuration ────────────────────────
    logger.info("Initial OSPF Neighbour Table:")
    state.print_ospf_neighbours()

    # ═══════════════════════════════════════════════════════════════
    # PHASE 1 – Configure all devices
    # ═══════════════════════════════════════════════════════════════
    InitialConfigurator(state).configure_all_devices()
    time.sleep(0.1)

    # ═══════════════════════════════════════════════════════════════
    # PHASE 2 – Baseline monitoring (everything should be UP)
    # ═══════════════════════════════════════════════════════════════
    logger.info("")
    logger.info("━" * 65)
    logger.info("PHASE 2 – BASELINE MONITORING CHECK")
    logger.info("━" * 65)
    failed = monitor.check_all_links()
    if not failed:
        logger.info("[MONITOR] ✓ Baseline OK – all links operational")
    time.sleep(0.1)

    # ═══════════════════════════════════════════════════════════════
    # PHASE 3A – Simulate failure of HQ ↔ Branch-1 primary link
    # ═══════════════════════════════════════════════════════════════
    logger.info("")
    logger.info("━" * 65)
    logger.info("PHASE 3A – FAULT INJECTION: WAN-001 (HQ ↔ Branch-1 Primary)")
    logger.info("━" * 65)
    logger.info("[SIM] Bringing down WAN-001 both endpoints ...")
    state.set_interface_status("HQ-R1",  "GigabitEthernet0/0", "down")
    state.set_interface_status("BR1-R1", "GigabitEthernet0/0", "down")

    failed = monitor.check_all_links()
    fo.handle_failures(failed)
    time.sleep(0.1)

    # Post-failover monitoring check
    logger.info("─── Post-Failover Check ───")
    monitor.check_all_links()

    # ═══════════════════════════════════════════════════════════════
    # PHASE 3B – Simulate failure of HQ ↔ Branch-2 primary link
    # ═══════════════════════════════════════════════════════════════
    logger.info("")
    logger.info("━" * 65)
    logger.info("PHASE 3B – FAULT INJECTION: WAN-003 (HQ ↔ Branch-2 Primary)")
    logger.info("━" * 65)
    logger.info("[SIM] Bringing down WAN-003 both endpoints ...")
    state.set_interface_status("HQ-R1",  "GigabitEthernet0/2", "down")
    state.set_interface_status("BR2-R1", "GigabitEthernet0/0", "down")

    failed = monitor.check_all_links()
    fo.handle_failures(failed)
    time.sleep(0.1)

    # ═══════════════════════════════════════════════════════════════
    # PHASE 4 – Restore primary links
    # ═══════════════════════════════════════════════════════════════
    logger.info("")
    logger.info("━" * 65)
    logger.info("PHASE 4 – PRIMARY LINK RECOVERY")
    logger.info("━" * 65)
    fo.recover_link("WAN-001")
    fo.recover_link("WAN-003")

    logger.info("─── Final Monitoring Check ───")
    monitor.check_all_links()

    # ═══════════════════════════════════════════════════════════════
    # FINAL REPORTS
    # ═══════════════════════════════════════════════════════════════
    logger.info("")
    logger.info("━" * 65)
    logger.info("FINAL REPORTS")
    logger.info("━" * 65)
    state.print_network_summary()
    logger.info("")
    state.print_ospf_neighbours()
    logger.info("")
    state.print_routing_table("HQ-R1")
    logger.info("")
    monitor.print_summary()
    logger.info("")
    fo.print_report()
    logger.info("")
    state.print_event_log()

    logger.info("")
    logger.info("╔═══════════════════════════════════════════════════════════╗")
    logger.info("║          Automation cycle complete – TechLink v1.0        ║")
    logger.info("╚═══════════════════════════════════════════════════════════╝")


if __name__ == "__main__":
    main()
