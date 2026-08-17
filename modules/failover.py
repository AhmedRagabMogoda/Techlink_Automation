"""
=============================================================================
TechLink Solutions – Failover & Recovery Module 
=============================================================================
Automatically responds to WAN link failures.

FAILOVER STEPS (when a primary WAN link goes down):
  1. Confirm the backup link for that route is up.
  2. Update the routing table to send traffic via the backup link.
  3. Push emergency config: raise cost on the failed link to 65535,
     lower cost on the backup link to 10 so OSPF prefers it.
  4. Validate connectivity with a ping over the backup path.
  5. Log the event.

RECOVERY (when the primary link comes back):
  1. Restore the primary interface to "up".
  2. Restore OSPF neighbour relationship.
  3. Revert routes back to prefer the primary link.
  4. Mark the failover event as recovered.
=============================================================================
"""

import logging
from datetime import datetime
from typing import List, Optional

from modules.network_state import NetworkState
from modules.monitoring import ping_simulate

logger = logging.getLogger("techlink")


class FailoverEvent:
    """Records one failover action for the audit trail."""
    def __init__(self, primary_id: str, backup_id: str):
        self.primary_id  = primary_id
        self.backup_id   = backup_id
        self.timestamp   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.activated   = False
        self.recovered   = False
        self.recovery_ts: Optional[str] = None


class FailoverManager:
    """Handles automatic failover and recovery for WAN links."""

    def __init__(self, state: NetworkState):
        self.state  = state
        self.events: List[FailoverEvent] = []

    # ------------------------------------------------------------------
    # PUBLIC API
    # ------------------------------------------------------------------

    def handle_failures(self, failed_link_ids: List[str]):
        """
        Called by the monitoring loop with a list of failed link IDs.
        Only primary links trigger failover. Backup link failures are alerts only.
        """
        if not failed_link_ids:
            logger.info("[FAILOVER] No failures to handle.")
            return

        for lid in failed_link_ids:
            link = self.state.get_wan_link(lid)
            if not link:
                logger.warning("[FAILOVER] Unknown link ID: %s", lid)
                continue
            if link["link_type"] == "wan_primary":
                self._activate_failover(link)
            else:
                logger.warning("[FAILOVER] ⚠  Backup link %s is also DOWN – "
                               "no redundancy path available!", lid)

    def recover_link(self, primary_link_id: str):
        """Restore a primary WAN link after it comes back up."""
        link = self.state.get_wan_link(primary_link_id)
        if not link or link["link_type"] != "wan_primary":
            logger.warning("[RECOVERY] %s is not a primary link", primary_link_id)
            return
        self._restore_primary(link)

    # ------------------------------------------------------------------
    # FAILOVER
    # ------------------------------------------------------------------

    def _activate_failover(self, primary: dict):
        pid = primary["link_id"]
        bid = primary.get("paired_backup")

        logger.info("")
        logger.info("!" * 65)
        logger.info("[FAILOVER] PRIMARY LINK DOWN: %s", pid)
        logger.info("[FAILOVER] %s", primary["description"])
        logger.info("!" * 65)

        if not bid:
            logger.error("[FAILOVER] No backup link configured for %s", pid)
            return

        backup = self.state.get_wan_link(bid)
        if not backup or not self.state.is_link_up(bid):
            logger.critical("[FAILOVER] Backup link %s is also DOWN – "
                            "connectivity LOST!", bid)
            return

        logger.info("[FAILOVER] Backup link %s is UP → switching over ...", bid)

        # Step 1: Mark OSPF neighbour as down on the failed link
        self.state.drop_ospf_neighbour(primary["device_a"], primary["device_b"])

        # Step 2: Redirect affected routes to backup
        self._reroute_via_backup(primary, backup)

        # Step 3: Push emergency configuration (cost changes)
        self._push_emergency_config(primary, backup)

        # Step 4: Validate backup connectivity with a ping
        self._validate_backup(backup)

        # Record event
        ev = FailoverEvent(pid, bid)
        ev.activated = True
        self.events.append(ev)

        logger.info("[FAILOVER] ✓ Failover complete – traffic now via %s", bid)
        logger.info("")

    def _reroute_via_backup(self, primary: dict, backup: dict):
        """Update routing tables on both routers to use the backup link."""
        for router in [primary["device_a"], primary["device_b"]]:
            rt      = self.state.get_routing_table(router)
            updated = 0
            for prefix, entry in rt.items():
                via = entry.get("via", "")
                # Is this route currently using the failed primary interface?
                if primary["iface_a"] in via or primary["iface_b"] in via:
                    bnh  = entry.get("backup_next_hop")
                    bvia = entry.get("backup_via")
                    bcst = entry.get("backup_cost")
                    if bnh and bvia:
                        self.state.update_route(router, prefix, {
                            "next_hop":        bnh,
                            "via":             bvia,
                            "cost":            bcst,
                            "type":            "O",
                            "failover_active": True,
                        })
                        updated += 1
            logger.info("[FAILOVER] %d route(s) redirected to backup on %s",
                        updated, router)

    def _push_emergency_config(self, primary: dict, backup: dict):
        """
        Raise OSPF cost on the failed link to 65535 so OSPF never uses it.
        Lower cost on the backup to 10 so it becomes the preferred path.
        """
        da, db = primary["device_a"], primary["device_b"]
        for device, failed_iface, backup_iface in [
            (da, primary["iface_a"], backup["iface_a"]),
            (db, primary["iface_b"], backup["iface_b"]),
        ]:
            cmds = [
                f"interface {failed_iface}",
                " ip ospf cost 65535",
                " description FAILED – DO NOT USE",
                f"interface {backup_iface}",
                " ip ospf cost 10",
                " description ACTIVE BACKUP",
            ]
            logger.info("[FAILOVER] Emergency config pushed to %s (%d commands)",
                        device, len(cmds))
            for cmd in cmds:
                logger.debug("[FAILOVER]   %s(config)# %s", device, cmd)

    def _validate_backup(self, backup: dict):
        """Ping over the backup link to confirm it's working."""
        result = ping_simulate(
            self.state,
            backup["device_a"], backup["ip_a"],
            backup["device_b"], backup["ip_b"],
            backup["link_id"],
        )
        if result.success:
            logger.info("[FAILOVER] ✓ Backup ping OK  %s → %s  %.1f ms",
                        result.src_device, result.dst_device, result.latency_ms)
        else:
            logger.error("[FAILOVER] ✗ Backup ping FAILED – escalate to NOC!")

    # ------------------------------------------------------------------
    # RECOVERY
    # ------------------------------------------------------------------

    def _restore_primary(self, primary: dict):
        pid = primary["link_id"]
        logger.info("")
        logger.info("=" * 65)
        logger.info("[RECOVERY] Restoring primary link: %s", pid)
        logger.info("=" * 65)

        # Bring interfaces back up
        self.state.set_interface_status(primary["device_a"], primary["iface_a"], "up")
        self.state.set_interface_status(primary["device_b"], primary["iface_b"], "up")

        # Restore OSPF neighbour relationship
        self.state.restore_ospf_neighbour(primary["device_a"], primary["device_b"])
        logger.info("[RECOVERY] OSPF neighbour restored on %s", pid)

        # Restore primary routes on both routers
        for router in [primary["device_a"], primary["device_b"]]:
            rt = self.state.get_routing_table(router)
            for prefix, entry in rt.items():
                if entry.get("failover_active"):
                    # Revert to the original primary routing entry
                    self.state.update_route(router, prefix, {
                        "next_hop": (primary["ip_b"] if router == primary["device_a"]
                                     else primary["ip_a"]),
                        "via": (primary["iface_a"] if router == primary["device_a"]
                                else primary["iface_b"]),
                        "cost": primary["ospf_cost"] + 2,
                        "type": "O",
                        "failover_active": False,
                    })

        # Update event record
        for ev in self.events:
            if ev.primary_id == pid and ev.activated and not ev.recovered:
                ev.recovered   = True
                ev.recovery_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        logger.info("[RECOVERY] ✓ Primary link %s restored", pid)
        logger.info("")

    # ------------------------------------------------------------------
    # REPORT
    # ------------------------------------------------------------------

    def print_report(self):
        logger.info("─" * 65)
        logger.info("FAILOVER REPORT")
        logger.info("─" * 65)
        if not self.events:
            logger.info("  No failover events recorded.")
        for i, ev in enumerate(self.events, 1):
            logger.info("  Event #%d", i)
            logger.info("    Primary  : %s", ev.primary_id)
            logger.info("    Backup   : %s", ev.backup_id)
            logger.info("    Triggered: %s", ev.timestamp)
            logger.info("    Recovered: %s  @ %s",
                        "YES" if ev.recovered else "PENDING",
                        ev.recovery_ts or "–")
        logger.info("─" * 65)
