# secure-campus-lab

A small company network for Cisco Packet Tracer: VLANs, 802.1Q trunks, redundant switches, Wi-Fi, OSPF, NAT and access lists, with a Python script that checks the design offline.

*Réseau d'entreprise segmenté pour Packet Tracer : VLAN, trunks, STP, Wi-Fi, OSPF, NAT, ACL et sécurité de couche 2.*

> **Status:** the configurations pass the offline checks below. The lab is built in [secure-campus-lab.pkt](secure-campus-lab.pkt) (Packet Tracer 9.0.1). All 13 tests [pass](#results-in-packet-tracer), tests 12 and 13 with the notes given there.

## What it is for

In a flat network, one infected laptop can reach every computer and server. This lab splits the company into zones and allows only the traffic each zone needs. A guest gets Internet and nothing else. Staff can use the intranet but cannot touch the switches.

It is also a place to practise: break a link, plug in a rogue device, and see which protection reacts.

## Topology

![Network diagram](docs/images/topology.png)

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

## How it works

A member of staff opens the intranet:

1. The PC is on a VLAN 20 port. The switch adds the VLAN tag when the frame leaves on a trunk.
2. R1 receives it on the VLAN 20 sub-interface and reads the `STAFF-IN` access list from top to bottom. The line for the web server matches, so the packet passes.
3. R1 routes it to VLAN 40. The server answers, and `SERVERS-IN` lets the answer out because the connection was opened by the client.

A guest tries the same page:

1. The guest access point is on a VLAN 30 port, so the traffic reaches R1 on another sub-interface.
2. `GUEST-IN` has no line that allows the intranet. The packet matches `deny ip any 192.168.0.0 0.0.255.255` and is dropped.
3. For an Internet site, the last line matches. R1 then replaces the private address with its public one (NAT).

## In real life

| In this lab | In a company |
|---|---|
| Staff, guest, server and admin VLANs | The same separation in offices, schools, hospitals and hotels |
| Guest Wi-Fi with Internet only | Visitor Wi-Fi in a shop or a hotel |
| SSH from the admin VLAN only | A management network or a bastion host |
| Access lists on one router | A firewall between zones, often a redundant pair |
| R2 and OSPF | A branch office, usually through a VPN or a private operator link |
| WPA2 with a shared key | WPA2 or WPA3 Enterprise, with one account per person |
| Port security | 802.1X, which authenticates each device |
| `verify.py` before pasting a configuration | Automatic checks before a network change |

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

The configurations in this repository:

![All checks pass](docs/images/verify-pass.png)

The same check after two deliberate mistakes, a wrong native VLAN on S2 and a missing `deny` line in the guest access list:

![The checker reports four problems](docs/images/verify-errors.png)

The device configurations, except the simulated ISP, also give 0 findings with [cisco-config-audit](https://github.com/dahorrimohamed-code-ece/cisco-config-audit).

## Results in Packet Tracer

![The lab in Packet Tracer](docs/images/pt-network.png)

**Test 1, trunks on S1:** three trunks, native VLAN 999, VLANs 10, 20, 30, 40 and 99.

![show interfaces trunk on S1](docs/images/pt-s1-trunks.png)

**Test 2, S1 is the root for VLAN 10 and S2 for VLAN 20.**

![S1 is the root of VLAN 10](docs/images/pt-test02-s1.png)

![S2 is the root of VLAN 20](docs/images/pt-test02-s2.png)

**Test 3, S3 blocks its port F0/24.**

![F0/24 in state Altn BLK](docs/images/pt-test03-s3.png)

**Test 4, R1 and R2 are OSPF neighbours.**

![OSPF neighbour 2.2.2.2 in state FULL](docs/images/pt-test04-r1.png)

**Test 5, a staff PC opens the intranet.**

![PC-STAFF1 shows the intranet page](docs/images/pt-staff-intranet.png)

**Test 6, a staff PC reaches the Internet site through NAT.**

![www.internet.lab opens](docs/images/pt-test06-web.png)

![show ip nat translations on R1](docs/images/pt-test06-nat.png)

**Test 7, a guest reaches the Internet site but not the intranet.**

![LAPTOP-GUEST shows the Internet page](docs/images/pt-guest-internet.png)

![LAPTOP-GUEST gets Request Timeout on the intranet](docs/images/pt-guest-blocked.png)

**Test 8, SSH works from the admin PC and times out from a staff PC.**

![SSH from PC-ADMIN reaches S1](docs/images/pt-test08-admin.png)

![SSH from a staff PC times out](docs/images/pt-test08-staff.png)

**Test 9, the published web site opens from the Internet.**

![INTERNET-WEB opens http://203.0.113.2](docs/images/pt-test09.png)

**Test 10, another PC on a staff port disables the port.**

![S2 F0/2 is err-disabled after a port security violation](docs/images/pt-test10.png)

**Test 11, BPDU guard disables the port where a spare switch is plugged in.**

![BPDU guard disables S3 F0/1](docs/images/pt-test11.png)

**Test 12, a rogue DHCP server on S3 F0/1.**

![Snooping off: the last leases come from the rogue, gateway 192.168.20.66](docs/images/pt-test12-before.png)

![Snooping on: the last request fails](docs/images/pt-test12-after.png)

To get a clear result, DHCP was also turned off on R1 (`no service dhcp`), and dynamic ARP inspection was switched off and on together with snooping, on S3. With snooping off the laptop took the rogue's gateway, 192.168.20.66. With it on, the request failed. Port security disabled the rogue's port first, so `clear port-security sticky` and `shutdown` / `no shutdown` were needed.

**Test 13, traffic survives when S2 G0/2 is shut down.**

![Continuous ping from PC-STAFF2 to the intranet](docs/images/pt-test13.png)

No ping was lost (47 sent, 47 received), although the test guide expects a few.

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
