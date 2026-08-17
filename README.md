# TechLink Solutions — Network Automation System



## Project Overview

This project automates the configuration, monitoring, and failover of the
TechLink Solutions enterprise network connecting three company sites:

| Site | Location | Router | L3 Switch |
|------|----------|--------|-----------|
| **HQ** | Cairo — Head Office | HQ-R1 (Cisco ISR 4331) | HQ-SW1 (Catalyst 3850) |
| **Branch 1** | Alexandria | BR1-R1 (Cisco ISR 4221) | BR1-SW1 (Catalyst 2960X) |
| **Branch 2** | Giza | BR2-R1 (Cisco ISR 4221) | BR2-SW1 (Catalyst 2960X) |

---

## Project Structure

```
techlink_automation/
│
├── main.py                    # Orchestrator — runs all 4 automation phases                
│
├── config/
│   └── device_config.py       # All device definitions, IPs, WAN links,
│                              # routing tables, and connectivity checks
├── modules/
│   ├── network_state.py       # Shared state store (interfaces, routes, OSPF)
│   ├── initial_config.py      # Builds IOS commands and pushes via SSH
│   ├── monitoring.py          # Simulates ICMP pings and link health checks
│   ├── failover.py            # Detects failures and switches to backup link
│   └── logger_setup.py        # Coloured console + timestamped file logging
│
├── logs/                      # Auto-created — one log file per run
└── README.md 
```

---

## Quick Start

```bash
# 1. Clone / extract the project
cd techlink_automation

# 2. Run the automation 
python main.py

```

> The simulation runs entirely in memory using mock SSH connections.  

---

## Network Design

### Topology — Hub and Spoke

```
                    ┌─────────────┐
                    │   HQ-R1     │  Cairo
                    │  10.0.1.1   │
                    │  10.0.3.1   │
                    └──────┬──────┘
                           │
              ┌────────────┴─────────────┐
              │                          │
        Primary (10)              Primary (10)
        Backup  (100)             Backup  (100)
              │                          │
     ┌────────▼───────┐       ┌──────────▼──────┐
     │    BR1-R1      │       │    BR2-R1        │
     │  10.0.1.2      │       │  10.0.3.2        │
     │  Alexandria    │       │  Giza            │
     └────────────────┘       └─────────────────┘
```

### WAN Links

| Link ID | Description | Network | HQ IP | Branch IP | OSPF Cost |
|---------|-------------|---------|-------|-----------|-----------|
| WAN-001 | HQ ↔ Branch-1 Primary | 10.0.1.0/30 | 10.0.1.1 | 10.0.1.2 | **10** |
| WAN-002 | HQ ↔ Branch-1 Backup  | 10.0.2.0/30 | 10.0.2.1 | 10.0.2.2 | **100** |
| WAN-003 | HQ ↔ Branch-2 Primary | 10.0.3.0/30 | 10.0.3.1 | 10.0.3.2 | **10** |
| WAN-004 | HQ ↔ Branch-2 Backup  | 10.0.4.0/30 | 10.0.4.1 | 10.0.4.2 | **100** |

### Router ↔ L3 Switch Uplinks

| Link | Router IP | Switch IP | Network |
|------|-----------|-----------|---------|
| HQ-R1 ↔ HQ-SW1 | 10.10.1.1/30 | 10.10.1.2/30 | 10.10.1.0/30 |
| BR1-R1 ↔ BR1-SW1 | 10.10.2.1/30 | 10.10.2.2/30 | 10.10.2.0/30 |
| BR2-R1 ↔ BR2-SW1 | 10.10.3.1/30 | 10.10.3.2/30 | 10.10.3.0/30 |

### LAN VLANs (per site)

| Site | VLAN 10 — Management | VLAN 20 — Users |
|------|----------------------|-----------------|
| HQ Cairo | 192.168.10.0/24 · GW 192.168.10.1 | 192.168.20.0/24 · GW 192.168.20.1 |
| Branch-1 Alexandria | 192.168.30.0/24 · GW 192.168.30.1 | 192.168.40.0/24 · GW 192.168.40.1 |
| Branch-2 Giza | 192.168.50.0/24 · GW 192.168.50.1 | 192.168.60.0/24 · GW 192.168.60.1 |

### OSPF Design

- **Protocol:** OSPF — Open Shortest Path First
- **Area:** Single Area 0 (all 6 devices)
- **Path selection:** Cost-based — Primary WAN (cost 10) always preferred over Backup (cost 100)
- **Convergence:** Automatic — when a primary link fails, OSPF recalculates and uses the backup

---

## Automation Phases

Running `python main.py` executes four phases in sequence:

```
Phase 1 — Configure    Push IOS CLI commands to all 6 devices via SSH
Phase 2 — Monitor      Baseline check — verify all WAN links are UP
Phase 3 — Failover     Simulate primary link failures and auto-recover
Phase 4 — Recovery     Restore primary links, verify normal operation
```

### Phase 1 — Initial Configuration

For each device, the script:
1. Opens a mock SSH session (`MockDeviceConnection`)
2. Builds a list of Cisco IOS CLI commands (hostname, interfaces, VLANs, OSPF)
3. Sends the commands via `send_config_set()`
4. Logs each interface with its IP and OSPF cost
5. Marks the device as configured in `NetworkState`

### Phase 2 — Monitoring

The monitor checks every WAN link by:
1. Verifying both interface endpoints are physically `UP`
2. Running a simulated ICMP ping between the two devices
3. Returning a list of any links that are `DOWN`

**Simulated latency:**
- Primary WAN links → ~5 ms (low cost, faster path)
- Backup WAN links → ~30 ms (high cost, slower path)

### Phase 3 — Automatic Failover

When the monitor reports a primary link as DOWN, the failover module:

```
Step 1  Confirm backup link is UP before proceeding
Step 2  Remove OSPF neighbour on the failed link
Step 3  Update routing table — redirect affected routes to backup link
Step 4  Push emergency config — set failed link OSPF cost to 65535,
         lower backup link cost to 10
Step 5  Validate backup connectivity with a ping
Step 6  Log the event with a timestamp
```

### Phase 4 — Recovery

When the primary circuit is restored:
1. Both endpoints of the primary interface return to `UP`
2. OSPF neighbour relationship is re-established
3. Routing table reverts to prefer the primary link
4. Failover event is marked as `recovered`

---

## Module Reference

### `config/device_config.py`
The single source of truth for the entire network.  
Contains: `NETWORK_DEVICES`, `WAN_LINKS`, `INITIAL_ROUTING_TABLES`, `CONNECTIVITY_CHECKS`

> To add a new branch: add one entry to `NETWORK_DEVICES` and two entries
> to `WAN_LINKS` (primary + backup). No other files need to change.

### `modules/network_state.py`
Shared mutable state passed to all other modules.  
Tracks: interface status, routing tables, OSPF neighbours, event audit log.

### `modules/initial_config.py`
Builds IOS CLI command lists and pushes them to devices.  
Contains `MockDeviceConnection` — replace with `netmiko.ConnectHandler` for real devices.

### `modules/monitoring.py`
Simulates ICMP echo probes across all WAN links.  
`ping_simulate()` returns success/failure and latency based on link state.

### `modules/failover.py`
Handles the full failover and recovery lifecycle.  
Each event is stored as a `FailoverEvent` with timestamps for audit purposes.

### `modules/logger_setup.py`
Configures two log handlers:
- **Console** — colour-coded by level (green=INFO, yellow=WARNING, red=ERROR)
- **File** — plain text saved to `logs/network_YYYYMMDD_HHMMSS.log`

---

## Connecting to Real Devices

The only change required to connect to real Cisco IOS devices is in
`modules/initial_config.py`.

Replace `MockDeviceConnection` with:

```python
from netmiko import ConnectHandler

conn = ConnectHandler(
    device_type = "cisco_ios",
    host        = dev["mgmt_ip"],
    username    = "admin",
    password    = os.environ["DEVICE_PASSWORD"],
    secret      = os.environ["DEVICE_ENABLE_SECRET"],
)
conn.enable()
# send_config_set() and send_command() are identical to the mock API
```

For parallel execution across all 6 devices simultaneously, wrap with
[Nornir](https://nornir.readthedocs.io/) + the `nornir-netmiko` plugin.

---

## Production Dependencies

```
netmiko >= 4.3.0      SSH to Cisco IOS / NX-OS / JunOS
paramiko >= 3.4.0     Low-level SSH (used internally by Netmiko)
icmplib  >= 3.0.3     Real ICMP echo (replace ping_simulate)
```



