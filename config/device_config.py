"""
=============================================================================
TechLink Solutions – Device Configuration Registry
=============================================================================

IP Scheme
---------
WAN primary  : 10.0.1.0/30 (HQ↔BR1)   10.0.3.0/30 (HQ↔BR2)
WAN backup   : 10.0.2.0/30 (HQ↔BR1)   10.0.4.0/30 (HQ↔BR2)
LAN uplinks  : 10.10.1.0/30            10.10.2.0/30  10.10.3.0/30
VLAN 10 MGMT : 192.168.10/30/50.0/24
VLAN 20 USERS: 192.168.20/40/60.0/24

OSPF Costs
----------
Primary WAN  : 10
Backup WAN   : 100
LAN uplinks  : 1
=============================================================================
"""

# ---------------------------------------------------------------------------
# DEVICE REGISTRY
# ---------------------------------------------------------------------------
NETWORK_DEVICES = {

    # ── HQ – Cairo ──────────────────────────────────────────────────────────
    "HQ-R1": {
        "hostname":    "HQ-R1",
        "site":        "HQ",
        "location":    "Cairo – Head Office",
        "device_type": "router",
        "model":       "Cisco ISR 4331",
        "mgmt_ip":     "192.168.10.10",
        "interfaces": {
            "GigabitEthernet0/0": {
                "description": "Primary WAN Link | HQ to Branch-1",
                "ip_address":  "10.0.1.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_primary",
                "peer_device": "BR1-R1",
                "peer_interface": "GigabitEthernet0/0",
                "ospf_cost":   10,
                "ospf_area":   0,
            },
            "GigabitEthernet0/1": {
                "description": "Backup WAN Link | HQ to Branch-1",
                "ip_address":  "10.0.2.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_backup",
                "peer_device": "BR1-R1",
                "peer_interface": "GigabitEthernet0/1",
                "ospf_cost":   100,
                "ospf_area":   0,
            },
            "GigabitEthernet0/2": {
                "description": "Primary WAN Link | HQ to Branch-2",
                "ip_address":  "10.0.3.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_primary",
                "peer_device": "BR2-R1",
                "peer_interface": "GigabitEthernet0/0",
                "ospf_cost":   10,
                "ospf_area":   0,
            },
            "GigabitEthernet0/3": {
                "description": "Backup WAN Link | HQ to Branch-2",
                "ip_address":  "10.0.4.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_backup",
                "peer_device": "BR2-R1",
                "peer_interface": "GigabitEthernet0/1",
                "ospf_cost":   100,
                "ospf_area":   0,
            },
            "GigabitEthernet0/4": {
                "description": "LAN Uplink | HQ-R1 to HQ-SW1",
                "ip_address":  "10.10.1.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "lan_uplink",
                "peer_device": "HQ-SW1",
                "peer_interface": "GigabitEthernet0/1",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
        },
        "ospf": {"process_id": 1},
    },

    "HQ-SW1": {
        "hostname":    "HQ-SW1",
        "site":        "HQ",
        "location":    "Cairo – Head Office",
        "device_type": "l3_switch",
        "model":       "Cisco Catalyst 3850",
        "mgmt_ip":     "192.168.10.2",
        "interfaces": {
            "GigabitEthernet0/1": {
                "description": "LAN Uplink | HQ-SW1 to HQ-R1",
                "ip_address":  "10.10.1.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "lan_uplink",
                "peer_device": "HQ-R1",
                "peer_interface": "GigabitEthernet0/4",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
            "Vlan10": {
                "description": "SVI | Management VLAN 10",
                "ip_address":  "192.168.10.1",
                "subnet_mask": "255.255.255.0",
                "prefix_len":  24,
                "status":      "up",
                "link_type":   "svi",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
            "Vlan20": {
                "description": "SVI | Users VLAN 20",
                "ip_address":  "192.168.20.1",
                "subnet_mask": "255.255.255.0",
                "prefix_len":  24,
                "status":      "up",
                "link_type":   "svi",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
        },
        "vlans": {
            10: {"name": "MGMT",  "description": "Management"},
            20: {"name": "USERS", "description": "User Workstations"},
        },
        "ospf": {"process_id": 1},
        "default_gateway": "10.10.1.1",
    },

    # ── Branch 1 – Alexandria ───────────────────────────────────────────────
    "BR1-R1": {
        "hostname":    "BR1-R1",
        "site":        "Branch1",
        "location":    "Alexandria – Branch 1",
        "device_type": "router",
        "model":       "Cisco ISR 4221",
        "mgmt_ip":     "192.168.30.10",
        "interfaces": {
            "GigabitEthernet0/0": {
                "description": "Primary WAN Link | Branch-1 to HQ",
                "ip_address":  "10.0.1.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_primary",
                "peer_device": "HQ-R1",
                "peer_interface": "GigabitEthernet0/0",
                "ospf_cost":   10,
                "ospf_area":   0,
            },
            "GigabitEthernet0/1": {
                "description": "Backup WAN Link | Branch-1 to HQ",
                "ip_address":  "10.0.2.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_backup",
                "peer_device": "HQ-R1",
                "peer_interface": "GigabitEthernet0/1",
                "ospf_cost":   100,
                "ospf_area":   0,
            },
            "GigabitEthernet0/2": {
                "description": "LAN Uplink | BR1-R1 to BR1-SW1",
                "ip_address":  "10.10.2.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "lan_uplink",
                "peer_device": "BR1-SW1",
                "peer_interface": "GigabitEthernet0/1",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
        },
        "ospf": {"process_id": 1},
    },

    "BR1-SW1": {
        "hostname":    "BR1-SW1",
        "site":        "Branch1",
        "location":    "Alexandria – Branch 1",
        "device_type": "l3_switch",
        "model":       "Cisco Catalyst 2960X",
        "mgmt_ip":     "192.168.30.2",
        "interfaces": {
            "GigabitEthernet0/1": {
                "description": "LAN Uplink | BR1-SW1 to BR1-R1",
                "ip_address":  "10.10.2.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "lan_uplink",
                "peer_device": "BR1-R1",
                "peer_interface": "GigabitEthernet0/2",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
            "Vlan10": {
                "description": "SVI | Management VLAN 10",
                "ip_address":  "192.168.30.1",
                "subnet_mask": "255.255.255.0",
                "prefix_len":  24,
                "status":      "up",
                "link_type":   "svi",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
            "Vlan20": {
                "description": "SVI | Users VLAN 20",
                "ip_address":  "192.168.40.1",
                "subnet_mask": "255.255.255.0",
                "prefix_len":  24,
                "status":      "up",
                "link_type":   "svi",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
        },
        "vlans": {
            10: {"name": "MGMT",  "description": "Management"},
            20: {"name": "USERS", "description": "User Workstations"},
        },
        "ospf": {"process_id": 1},
        "default_gateway": "10.10.2.1",
    },

    # ── Branch 2 – Giza ─────────────────────────────────────────────────────
    "BR2-R1": {
        "hostname":    "BR2-R1",
        "site":        "Branch2",
        "location":    "Giza – Branch 2",
        "device_type": "router",
        "model":       "Cisco ISR 4221",
        "mgmt_ip":     "192.168.50.10",
        "interfaces": {
            "GigabitEthernet0/0": {
                "description": "Primary WAN Link | Branch-2 to HQ",
                "ip_address":  "10.0.3.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_primary",
                "peer_device": "HQ-R1",
                "peer_interface": "GigabitEthernet0/2",
                "ospf_cost":   10,
                "ospf_area":   0,
            },
            "GigabitEthernet0/1": {
                "description": "Backup WAN Link | Branch-2 to HQ",
                "ip_address":  "10.0.4.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "wan_backup",
                "peer_device": "HQ-R1",
                "peer_interface": "GigabitEthernet0/3",
                "ospf_cost":   100,
                "ospf_area":   0,
            },
            "GigabitEthernet0/2": {
                "description": "LAN Uplink | BR2-R1 to BR2-SW1",
                "ip_address":  "10.10.3.1",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "lan_uplink",
                "peer_device": "BR2-SW1",
                "peer_interface": "GigabitEthernet0/1",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
        },
        "ospf": {"process_id": 1},
    },

    "BR2-SW1": {
        "hostname":    "BR2-SW1",
        "site":        "Branch2",
        "location":    "Giza – Branch 2",
        "device_type": "l3_switch",
        "model":       "Cisco Catalyst 2960X",
        "mgmt_ip":     "192.168.50.2",
        "interfaces": {
            "GigabitEthernet0/1": {
                "description": "LAN Uplink | BR2-SW1 to BR2-R1",
                "ip_address":  "10.10.3.2",
                "subnet_mask": "255.255.255.252",
                "prefix_len":  30,
                "status":      "up",
                "link_type":   "lan_uplink",
                "peer_device": "BR2-R1",
                "peer_interface": "GigabitEthernet0/2",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
            "Vlan10": {
                "description": "SVI | Management VLAN 10",
                "ip_address":  "192.168.50.1",
                "subnet_mask": "255.255.255.0",
                "prefix_len":  24,
                "status":      "up",
                "link_type":   "svi",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
            "Vlan20": {
                "description": "SVI | Users VLAN 20",
                "ip_address":  "192.168.60.1",
                "subnet_mask": "255.255.255.0",
                "prefix_len":  24,
                "status":      "up",
                "link_type":   "svi",
                "ospf_cost":   1,
                "ospf_area":   0,
            },
        },
        "vlans": {
            10: {"name": "MGMT",  "description": "Management"},
            20: {"name": "USERS", "description": "User Workstations"},
        },
        "ospf": {"process_id": 1},
        "default_gateway": "10.10.3.1",
    },
}

# ---------------------------------------------------------------------------
# WAN LINK REGISTRY
# ---------------------------------------------------------------------------
WAN_LINKS = [
    {
        "link_id":       "WAN-001",
        "description":   "HQ-Cairo to Branch-1-Alexandria | Primary",
        "device_a":      "HQ-R1",  "iface_a": "GigabitEthernet0/0", "ip_a": "10.0.1.1",
        "device_b":      "BR1-R1", "iface_b": "GigabitEthernet0/0", "ip_b": "10.0.1.2",
        "link_type":     "wan_primary",
        "capacity_mbps": 100,
        "provider":      "Primary WAN Link",
        "ospf_cost":     10,
        "paired_backup": "WAN-002",
    },
    {
        "link_id":       "WAN-002",
        "description":   "HQ-Cairo to Branch-1-Alexandria | Backup",
        "device_a":      "HQ-R1",  "iface_a": "GigabitEthernet0/1", "ip_a": "10.0.2.1",
        "device_b":      "BR1-R1", "iface_b": "GigabitEthernet0/1", "ip_b": "10.0.2.2",
        "link_type":     "wan_backup",
        "capacity_mbps": 50,
        "provider":      "Backup WAN Link",
        "ospf_cost":     100,
        "paired_backup": None,
    },
    {
        "link_id":       "WAN-003",
        "description":   "HQ-Cairo to Branch-2-Giza | Primary",
        "device_a":      "HQ-R1",  "iface_a": "GigabitEthernet0/2", "ip_a": "10.0.3.1",
        "device_b":      "BR2-R1", "iface_b": "GigabitEthernet0/0", "ip_b": "10.0.3.2",
        "link_type":     "wan_primary",
        "capacity_mbps": 100,
        "provider":      "Primary WAN Link",
        "ospf_cost":     10,
        "paired_backup": "WAN-004",
    },
    {
        "link_id":       "WAN-004",
        "description":   "HQ-Cairo to Branch-2-Giza | Backup",
        "device_a":      "HQ-R1",  "iface_a": "GigabitEthernet0/3", "ip_a": "10.0.4.1",
        "device_b":      "BR2-R1", "iface_b": "GigabitEthernet0/1", "ip_b": "10.0.4.2",
        "link_type":     "wan_backup",
        "capacity_mbps": 50,
        "provider":      "Backup WAN Link",
        "ospf_cost":     100,
        "paired_backup": None,
    },
]

# ---------------------------------------------------------------------------
# INITIAL ROUTING TABLES  (OSPF Single Area 0 — all routes type "O")
# ---------------------------------------------------------------------------
INITIAL_ROUTING_TABLES = {
    "HQ-R1": {
        "10.10.1.0/30":    {"next_hop": "directly",  "via": "GigabitEthernet0/4", "cost": 1,   "type": "C"},
        "10.0.1.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/0", "cost": 10,  "type": "C"},
        "10.0.2.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/1", "cost": 100, "type": "C"},
        "10.0.3.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/2", "cost": 10,  "type": "C"},
        "10.0.4.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/3", "cost": 100, "type": "C"},
        "10.10.2.0/30":    {"next_hop": "10.0.1.2",  "via": "GigabitEthernet0/0", "cost": 11,  "type": "O"},
        "10.10.3.0/30":    {"next_hop": "10.0.3.2",  "via": "GigabitEthernet0/2", "cost": 11,  "type": "O"},
        "192.168.10.0/24": {"next_hop": "10.10.1.2", "via": "GigabitEthernet0/4", "cost": 2,   "type": "O"},
        "192.168.20.0/24": {"next_hop": "10.10.1.2", "via": "GigabitEthernet0/4", "cost": 2,   "type": "O"},
        "192.168.30.0/24": {
            "next_hop": "10.0.1.2",  "via": "GigabitEthernet0/0", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.2.2", "backup_via": "GigabitEthernet0/1", "backup_cost": 102,
        },
        "192.168.40.0/24": {
            "next_hop": "10.0.1.2",  "via": "GigabitEthernet0/0", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.2.2", "backup_via": "GigabitEthernet0/1", "backup_cost": 102,
        },
        "192.168.50.0/24": {
            "next_hop": "10.0.3.2",  "via": "GigabitEthernet0/2", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.4.2", "backup_via": "GigabitEthernet0/3", "backup_cost": 102,
        },
        "192.168.60.0/24": {
            "next_hop": "10.0.3.2",  "via": "GigabitEthernet0/2", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.4.2", "backup_via": "GigabitEthernet0/3", "backup_cost": 102,
        },
    },
    "BR1-R1": {
        "10.0.1.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/0", "cost": 10,  "type": "C"},
        "10.0.2.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/1", "cost": 100, "type": "C"},
        "10.10.2.0/30":    {"next_hop": "directly",  "via": "GigabitEthernet0/2", "cost": 1,   "type": "C"},
        "10.10.1.0/30":    {"next_hop": "10.0.1.1",  "via": "GigabitEthernet0/0", "cost": 11,  "type": "O"},
        "192.168.30.0/24": {"next_hop": "10.10.2.2", "via": "GigabitEthernet0/2", "cost": 2,   "type": "O"},
        "192.168.40.0/24": {"next_hop": "10.10.2.2", "via": "GigabitEthernet0/2", "cost": 2,   "type": "O"},
        "192.168.10.0/24": {
            "next_hop": "10.0.1.1",  "via": "GigabitEthernet0/0", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.2.1", "backup_via": "GigabitEthernet0/1", "backup_cost": 102,
        },
        "192.168.20.0/24": {
            "next_hop": "10.0.1.1",  "via": "GigabitEthernet0/0", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.2.1", "backup_via": "GigabitEthernet0/1", "backup_cost": 102,
        },
    },
    "BR2-R1": {
        "10.0.3.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/0", "cost": 10,  "type": "C"},
        "10.0.4.0/30":     {"next_hop": "directly",  "via": "GigabitEthernet0/1", "cost": 100, "type": "C"},
        "10.10.3.0/30":    {"next_hop": "directly",  "via": "GigabitEthernet0/2", "cost": 1,   "type": "C"},
        "10.10.1.0/30":    {"next_hop": "10.0.3.1",  "via": "GigabitEthernet0/0", "cost": 11,  "type": "O"},
        "192.168.50.0/24": {"next_hop": "10.10.3.2", "via": "GigabitEthernet0/2", "cost": 2,   "type": "O"},
        "192.168.60.0/24": {"next_hop": "10.10.3.2", "via": "GigabitEthernet0/2", "cost": 2,   "type": "O"},
        "192.168.10.0/24": {
            "next_hop": "10.0.3.1",  "via": "GigabitEthernet0/0", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.4.1", "backup_via": "GigabitEthernet0/1", "backup_cost": 102,
        },
        "192.168.20.0/24": {
            "next_hop": "10.0.3.1",  "via": "GigabitEthernet0/0", "cost": 12,  "type": "O",
            "backup_next_hop": "10.0.4.1", "backup_via": "GigabitEthernet0/1", "backup_cost": 102,
        },
    },
}

# ---------------------------------------------------------------------------
# CONNECTIVITY CHECKS  (used by monitoring module)
# ---------------------------------------------------------------------------
CONNECTIVITY_CHECKS = [
    {"src_device": "HQ-R1",   "src_ip": "10.0.1.1",     "dst_device": "BR1-R1",  "dst_ip": "10.0.1.2",     "link": "WAN-001"},
    {"src_device": "HQ-R1",   "src_ip": "10.0.2.1",     "dst_device": "BR1-R1",  "dst_ip": "10.0.2.2",     "link": "WAN-002"},
    {"src_device": "HQ-R1",   "src_ip": "10.0.3.1",     "dst_device": "BR2-R1",  "dst_ip": "10.0.3.2",     "link": "WAN-003"},
    {"src_device": "HQ-R1",   "src_ip": "10.0.4.1",     "dst_device": "BR2-R1",  "dst_ip": "10.0.4.2",     "link": "WAN-004"},
    {"src_device": "HQ-SW1",  "src_ip": "192.168.10.1", "dst_device": "BR1-SW1", "dst_ip": "192.168.30.1", "link": "WAN-001"},
    {"src_device": "HQ-SW1",  "src_ip": "192.168.10.1", "dst_device": "BR2-SW1", "dst_ip": "192.168.50.1", "link": "WAN-003"},
]
