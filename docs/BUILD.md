# Build the lab in Packet Tracer

## 1. Place the devices

| Device | Model |
|---|---|
| R1, R2, ISP | 2911 |
| S1, S2, S3 | 2960-24TT |
| AP-CORP, AP-GUEST | AP-PT |
| SRV-WEB, SRV-LOG, INTERNET-WEB | Server-PT |
| PC-ADMIN, PC-STAFF1, PC-STAFF2, PC-BRANCH | PC-PT |
| LAPTOP-STAFF, LAPTOP-GUEST | Laptop-PT |

## 2. Connect them

Straight-through cable, except where noted.

| From | To |
|---|---|
| R1 G0/0 | S1 G0/1 |
| R1 G0/1 | ISP G0/0 (crossover) |
| R1 G0/2 | R2 G0/0 (crossover) |
| S1 G0/2 | S2 G0/1 (crossover) |
| S2 G0/2 | S3 G0/1 (crossover) |
| S1 F0/24 | S3 F0/24 (crossover) |
| S1 F0/1, F0/2 | SRV-WEB, SRV-LOG |
| S2 F0/1, F0/2 | PC-ADMIN, PC-STAFF1 |
| S3 F0/1, F0/2, F0/3 | PC-STAFF2, AP-CORP, AP-GUEST |
| R2 G0/1 | PC-BRANCH (crossover) |
| ISP G0/1 | INTERNET-WEB (crossover) |

## 3. Paste the configurations

On each device, open **CLI**, answer `no` to the setup dialog, type `enable` then `configure terminal`, and paste its file from `configs/`. Start with S1, S2 and S3, then R1, R2 and ISP. Finish each one with `copy running-config startup-config`.

If `crypto key generate rsa general-keys modulus 2048` is refused, type `crypto key generate rsa` and answer `2048`, then enter `ip ssh version 2` again.

Read the output after each paste. A `% Invalid input` line was not applied.

The word `established` in the R1 access lists is also missing from the online Packet Tracer command list. If your version refuses it, enter the same lines without that word, in the same position. The filter is then weaker: it checks only addresses and ports, not whether the connection was already open.

## 4. Set up the servers

| Server | Address | Gateway | Services |
|---|---|---|---|
| SRV-WEB | 192.168.40.10/24 | 192.168.40.1 | HTTP on; DNS on |
| SRV-LOG | 192.168.40.20/24 | 192.168.40.1 | Syslog on; NTP on |
| INTERNET-WEB | 198.51.100.10/24 | 198.51.100.1 | HTTP on |

DNS records on SRV-WEB (type A):

- `intranet.campus.lab` → 192.168.40.10
- `www.internet.lab` → 198.51.100.10

Turn off the services you do not use.

## 5. Set up the Wi-Fi

| Access point | SSID | Security | Key |
|---|---|---|---|
| AP-CORP | CAMPUS-CORP | WPA2-PSK, AES | `LabCorpWifi1` |
| AP-GUEST | CAMPUS-GUEST | WPA2-PSK, AES | `LabGuestWifi1` |

Use a different channel on each, for example 1 and 6. On each laptop, switch the power off, replace the wired module with **WPC300N**, switch it on again, then enter the SSID and key in **Config > Wireless0**.

## 6. Turn on DHCP

Set PC-ADMIN, PC-STAFF1, PC-STAFF2, PC-BRANCH and both laptops to DHCP. Run tests 1 to 9 in [TESTS.md](TESTS.md).

## 7. Add DHCP snooping and ARP inspection

Paste the files from `configs/l2-security/` on S1, S2 and S3. Then renew the address of each PC and laptop with `ipconfig /release` and `ipconfig /renew`: ARP inspection blocks a client until the switch has seen its DHCP lease.

These commands are missing from the online Packet Tracer command list, so an older version may refuse them. The rest of the lab works without them.
