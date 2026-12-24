# Tests

Write the real result next to each test and keep a screenshot in `docs/`.

## Network

| # | Do this | Expected |
|---|---|---|
| 1 | `show interfaces trunk` on S1 | 3 trunks, native VLAN 999, VLANs 10,20,30,40,99 |
| 2 | `show spanning-tree vlan 10` on S1, then VLAN 20 on S2 | "This bridge is the root" on both |
| 3 | `show spanning-tree vlan 10` on S3 | F0/24 is blocked (Altn BLK) |
| 4 | `show ip ospf neighbor` on R1 | R2 in state FULL |
| 5 | PC-STAFF1 opens `http://intranet.campus.lab` | Page opens |
| 6 | PC-STAFF1 opens `http://www.internet.lab`, then `show ip nat translations` on R1 | Page opens, one translation is listed |

## Security

| # | Do this | Expected |
|---|---|---|
| 7 | LAPTOP-GUEST opens `http://www.internet.lab`, then `http://192.168.40.10` | First works, second is blocked |
| 8 | `ssh -l admin 192.168.99.11` from PC-ADMIN, then from PC-STAFF1 | Works for the admin only |
| 9 | INTERNET-WEB opens `http://203.0.113.2` | The published site opens |
| 10 | Unplug PC-STAFF1 from S2 F0/2, plug in another PC and ping | Port goes to err-disabled |
| 11 | Plug a spare switch into S3 F0/1 | BPDU guard disables the port |
| 12 | Plug a server with DHCP on into a staff port, before and after step 7 of the build | After: its offers are dropped |

A ping from staff or guest to its own gateway fails on purpose: the access lists block every internal address that is not needed.

To bring back an err-disabled port: put the right device back, then `shutdown` and `no shutdown`. For test 10, run `clear port-security sticky` first if the wrong address was learned.

## Resilience

| # | Do this | Expected |
|---|---|---|
| 13 | Run `ping -t 192.168.40.10` on PC-STAFF2, then `shutdown` on S2 G0/2 | A few pings are lost, then traffic uses S1–S3 F0/24 |
