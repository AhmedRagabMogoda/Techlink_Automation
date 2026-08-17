"""
=============================================================================
TechLink Solutions – Initial Configuration Module
=============================================================================
Simulates pushing Cisco IOS configurations to all 6 devices via SSH.

In production, replace MockDeviceConnection with:
    from netmiko import ConnectHandler
    conn = ConnectHandler(device_type="cisco_ios", host=mgmt_ip, ...)

All devices run OSPF Single Area 0. No loopbacks. No multi-area.
=============================================================================
"""

import logging
import time
from typing import List

from modules.network_state import NetworkState

logger = logging.getLogger("techlink")


# ---------------------------------------------------------------------------
# MOCK SSH CONNECTION  (replace with real Netmiko in production)
# ---------------------------------------------------------------------------

class MockDeviceConnection:
    """Simulates a Netmiko SSH session to a Cisco IOS device."""

    def __init__(self, hostname: str, mgmt_ip: str):
        self.hostname = hostname
        self.mgmt_ip  = mgmt_ip
        self._connected = False

    def connect(self) -> bool:
        time.sleep(0.03)  # simulate handshake
        self._connected = True
        logger.info("[SSH]  Connected to %s (%s)", self.hostname, self.mgmt_ip)
        return True

    def send_config_set(self, commands: List[str]) -> str:
        if not self._connected:
            raise RuntimeError(f"Not connected to {self.hostname}")
        return "\n".join(f"{self.hostname}(config)# {cmd}" for cmd in commands)

    def send_command(self, command: str) -> str:
        if not self._connected:
            raise RuntimeError(f"Not connected to {self.hostname}")
        return f"[{self.hostname}] {command} → OK"

    def disconnect(self):
        self._connected = False
        logger.debug("[SSH]  Disconnected from %s", self.hostname)


# ---------------------------------------------------------------------------
# COMMAND BUILDERS
# ---------------------------------------------------------------------------

def _wildcard(mask: str) -> str:
    """Convert subnet mask to OSPF wildcard mask.  255.255.255.252 → 0.0.0.3"""
    return ".".join(str(255 - int(o)) for o in mask.split("."))


def _build_router_commands(hostname: str, dev: dict) -> List[str]:
    """Build a list of IOS CLI commands for a router."""
    cmds = [
        f"hostname {hostname}",
        "ip routing",
        "no ip domain-lookup",
        "service timestamps log datetime msec",
        "logging buffered 16384",
    ]

    # Interfaces
    for iface, cfg in dev["interfaces"].items():
        cmds += [f"interface {iface}",
                 f" description {cfg['description']}",
                 f" ip address {cfg['ip_address']} {cfg['subnet_mask']}",
                 f" ip ospf cost {cfg['ospf_cost']}",
                 " no shutdown"]

    # OSPF – single area 0 for all interfaces
    cmds += [f"router ospf {dev['ospf']['process_id']}",
             " auto-cost reference-bandwidth 1000",
             " passive-interface default"]

    for iface, cfg in dev["interfaces"].items():
        cmds.append(f" no passive-interface {iface}")
        wc = _wildcard(cfg["subnet_mask"])
        cmds.append(f" network {cfg['ip_address']} {wc} area 0")

    return cmds


def _build_switch_commands(hostname: str, dev: dict) -> List[str]:
    """Build a list of IOS CLI commands for a Layer-3 switch."""
    cmds = [
        f"hostname {hostname}",
        "ip routing",
        "no ip domain-lookup",
        "service timestamps log datetime msec",
        "logging buffered 16384",
        "spanning-tree mode rapid-pvst",
    ]

    # VLANs
    for vid, vlan in dev.get("vlans", {}).items():
        cmds += [f"vlan {vid}", f" name {vlan['name']}"]

    # Interfaces and SVIs
    for iface, cfg in dev["interfaces"].items():
        cmds += [f"interface {iface}",
                 f" description {cfg['description']}"]
        if iface.startswith("Vlan"):
            cmds += [f" ip address {cfg['ip_address']} {cfg['subnet_mask']}",
                     f" ip ospf cost {cfg['ospf_cost']}",
                     " no shutdown"]
        else:
            cmds += [" no switchport",
                     f" ip address {cfg['ip_address']} {cfg['subnet_mask']}",
                     f" ip ospf cost {cfg['ospf_cost']}",
                     " no shutdown"]

    # Default gateway (static route toward the router)
    if dev.get("default_gateway"):
        cmds.append(f"ip route 0.0.0.0 0.0.0.0 {dev['default_gateway']}")

    # OSPF – single area 0
    cmds += [f"router ospf {dev['ospf']['process_id']}",
             " auto-cost reference-bandwidth 1000",
             " passive-interface default"]

    for iface, cfg in dev["interfaces"].items():
        if not iface.startswith("Vlan"):
            cmds.append(f" no passive-interface {iface}")
        wc = _wildcard(cfg["subnet_mask"])
        cmds.append(f" network {cfg['ip_address']} {wc} area 0")

    return cmds


# ---------------------------------------------------------------------------
# CONFIGURATOR
# ---------------------------------------------------------------------------

class InitialConfigurator:
    """Pushes initial configuration to all devices in the network."""

    def __init__(self, state: NetworkState):
        self.state = state

    def configure_all_devices(self):
        logger.info("─" * 65)
        logger.info("PHASE 1 – Initial Device Configuration")
        logger.info("─" * 65)

        for hostname, dev in self.state.devices.items():
            self._configure_device(hostname, dev)

        logger.info("─" * 65)
        logger.info("PHASE 1 COMPLETE  –  %d / %d devices configured",
                    len(self.state.configured), len(self.state.devices))
        logger.info("─" * 65)

    def _configure_device(self, hostname: str, dev: dict):
        logger.info("")
        logger.info("┌─ Configuring: %-10s [%s] @ %s",
                    hostname, dev["device_type"].upper(), dev["mgmt_ip"])

        conn = MockDeviceConnection(hostname, dev["mgmt_ip"])
        try:
            conn.connect()
        except Exception as exc:
            logger.error("[CONFIG] Connection failed to %s: %s", hostname, exc)
            return

        if dev["device_type"] == "router":
            cmds = _build_router_commands(hostname, dev)
        else:
            cmds = _build_switch_commands(hostname, dev)

        logger.info("[CONFIG] Pushing %d commands to %s ...", len(cmds), hostname)
        try:
            output = conn.send_config_set(cmds)
            for line in output.splitlines():
                logger.debug("  %s", line)
        except Exception as exc:
            logger.error("[CONFIG] Push failed on %s: %s", hostname, exc)
            conn.disconnect()
            return

        self.state.configured.add(hostname)
        conn.disconnect()

        logger.info("[CONFIG] Interface summary for %s:", hostname)
        for iface, cfg in dev["interfaces"].items():
            sym = "✓" if cfg["status"] == "up" else "✗"
            logger.info("         %s  %-26s  %-18s  cost=%-4s  %s",
                        sym, iface,
                        f"{cfg['ip_address']}/{cfg['prefix_len']}",
                        cfg["ospf_cost"],
                        cfg["description"][:45])
        logger.info("└─ %s: done ✓", hostname)
