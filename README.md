# secure-campus-lab

A small company network for Cisco Packet Tracer: VLANs, 802.1Q trunks, redundant switches, Wi-Fi, OSPF, NAT and access lists, with a Python script that checks the design offline.

*Réseau d'entreprise segmenté pour Packet Tracer : VLAN, trunks, STP, Wi-Fi, OSPF, NAT, ACL et sécurité de couche 2.*

> **Status:** the configurations pass the offline checks below. The Packet Tracer file and its test results are still to be added.

## Topology

```mermaid
flowchart TB
  WEB[Internet web server] --- ISP
  ISP ---|203.0.113.0/30| R1
  R1 ---|OSPF area 0| R2 --- PCB[PC-BRANCH]
  R1 ===|trunk| S1
  S1 ===|trunk| S2
  S2 ===|trunk| S3
  S1 -.-|backup trunk, blocked by STP| S3
  S1 --- SW[SRV-WEB] & SL[SRV-LOG]
  S2 --- PA[PC-ADMIN] & P1[PC-STAFF1]
  S3 --- P2[PC-STAFF2] & AC[AP-CORP] & AG[AP-GUEST]
  AC -.- LS[Staff laptop]
  AG -.- LG[Guest laptop]
```

| VLAN | Name | Network | Who |
|---|---|---|---|
| 10 | ADMIN | 192.168.10.0/24 | Administrator |
| 20 | STAFF | 192.168.20.0/24 | Staff PCs and company Wi-Fi |
| 30 | GUEST | 192.168.30.0/24 | Guest Wi-Fi |
| 40 | SERVERS | 192.168.40.0/24 | Web, DNS and log servers |
| 99 | MGMT | 192.168.99.0/24 | Switch management |
| 998 | PARKING | none | Unused ports, shut down |
| 999 | NATIVE | none | Native VLAN of the trunks |

The branch LAN is 192.168.50.0/24, behind R2.

## Security policy

| From | Can reach | Cannot reach |
|---|---|---|
| Admin | Everything, and is the only one with SSH | |
| Staff | Intranet, DNS, Internet | Log server, switches, admin PC |
| Guest | DNS, Internet | Every internal network |
| Branch | Intranet, DNS, Internet | Staff, admin, management |
| Servers | Answers only | Opening a new connection |
| Internet | Published web site, port 80 | Everything else |

## What it covers

- **Layer 2:** VLANs, trunks with an explicit VLAN list, unused native VLAN, DTP off, Rapid PVST+ with S1 as root (S2 for VLAN 20)
- **Port protection:** port security, PortFast with BPDU guard, DHCP snooping, dynamic ARP inspection
- **Wi-Fi:** two access points, one per VLAN, with WPA2-PSK and AES
- **Layer 3:** router-on-a-stick, DHCP, OSPF with MD5 authentication, NAT overload and one published port
- **Management:** SSH v2 only, filtered by access list, login throttling on the routers, remote syslog

## Check the design

Python standard library only.

```bash
python3 verify.py             # trunks, VLANs, addresses, and 19 traffic cases against the ACLs
python3 -m unittest -v
```

`verify.py` compares both ends of every trunk, looks for missing VLANs and duplicate addresses, then runs each traffic case through the access lists with the first-match rule.

The device configurations, except the simulated ISP, also give 0 findings with [cisco-config-audit](https://github.com/dahorrimohamed-code-ece/cisco-config-audit).

## Build it

Follow [docs/BUILD.md](docs/BUILD.md), then run the tests in [docs/TESTS.md](docs/TESTS.md).

## Design choices

- **No root guard.** If the S1–S2 link fails, S3 must carry the BPDUs of the other root. Root guard on the ports facing S3 would then block them and cut the network in two.
- **DHCP snooping is a separate step.** It is easier to see what it protects against by running the rogue DHCP test before and after.
- **Servers cannot open connections.** If the web server is compromised, it cannot be used to attack the other VLANs.

## Limits

- `verify.py` checks the text of the configurations. It does not emulate Cisco devices.
- OSPF uses MD5 and Wi-Fi uses a shared key because Packet Tracer supports them. In production, prefer SHA authentication and WPA2 or WPA3 Enterprise.
- The passwords are examples for a lab. Never reuse them.
