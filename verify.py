#!/usr/bin/env python3
"""Check the lab design offline: trunks, addressing and the ACL policy."""
import ipaddress
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent
PORTS = {"domain": 53, "bootps": 67, "bootpc": 68}

# (name, ACL, protocol, source, source port, destination, destination port, flag, expected)
POLICY = [
    ("Staff opens the intranet", "STAFF-IN", "tcp", "192.168.20.21", 50000, "192.168.40.10", 80, "", True),
    ("Staff resolves a name", "STAFF-IN", "udp", "192.168.20.21", 50000, "192.168.40.10", 53, "", True),
    ("Staff opens an Internet site", "STAFF-IN", "tcp", "192.168.20.21", 50000, "198.51.100.10", 80, "", True),
    ("Staff reaches the log server", "STAFF-IN", "udp", "192.168.20.21", 50000, "192.168.40.20", 514, "", False),
    ("Staff opens SSH on a switch", "STAFF-IN", "tcp", "192.168.20.21", 50000, "192.168.99.11", 22, "", False),
    ("Staff reaches the admin PC", "STAFF-IN", "tcp", "192.168.20.21", 50000, "192.168.10.21", 445, "", False),
    ("Staff answers an admin ping", "STAFF-IN", "icmp", "192.168.20.21", None, "192.168.10.21", None, "echo-reply", True),
    ("Guest gets an address by DHCP", "GUEST-IN", "udp", "0.0.0.0", 68, "255.255.255.255", 67, "", True),
    ("Guest resolves a name", "GUEST-IN", "udp", "192.168.30.21", 50000, "192.168.40.10", 53, "", True),
    ("Guest opens an Internet site", "GUEST-IN", "tcp", "192.168.30.21", 50000, "198.51.100.10", 80, "", True),
    ("Guest opens the intranet", "GUEST-IN", "tcp", "192.168.30.21", 50000, "192.168.40.10", 80, "", False),
    ("Guest pings a staff PC", "GUEST-IN", "icmp", "192.168.30.21", None, "192.168.20.21", None, "echo", False),
    ("Web server answers a client", "SERVERS-IN", "tcp", "192.168.40.10", 80, "192.168.20.21", 50000, "established", True),
    ("Web server starts a connection", "SERVERS-IN", "tcp", "192.168.40.10", 50000, "198.51.100.10", 443, "", False),
    ("Branch opens the intranet", "BRANCH-IN", "tcp", "192.168.50.21", 50000, "192.168.40.10", 80, "", True),
    ("Branch reaches the admin PC", "BRANCH-IN", "tcp", "192.168.50.21", 50000, "192.168.10.21", 445, "", False),
    ("R2 exchanges OSPF with R1", "BRANCH-IN", "ospf", "10.0.0.2", None, "224.0.0.5", None, "", True),
    ("Internet opens the published site", "WAN-IN", "tcp", "198.51.100.10", 50000, "203.0.113.2", 80, "", True),
    ("Internet opens SSH on R1", "WAN-IN", "tcp", "198.51.100.10", 50000, "203.0.113.2", 22, "", False),
]


def parse(text):
    """Return {header: [child lines]} for an IOS configuration."""
    result, current = {}, None
    for raw in text.splitlines():
        if not raw.strip() or raw.startswith("!"):
            continue
        if raw.startswith(" ") and current:
            result[current].append(raw.strip())
        else:
            current = raw.strip()
            result.setdefault(current, [])
    return result


def load(folder=ROOT / "configs"):
    return {p.stem: parse(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.cfg"))}


def value(lines, prefix):
    return next((l[len(prefix):].strip() for l in lines if l.startswith(prefix)), None)


def address(tokens):
    if tokens[0] == "any":
        return (0, 0xFFFFFFFF), tokens[1:]
    if tokens[0] == "host":
        return (int(ipaddress.ip_address(tokens[1])), 0), tokens[2:]
    return tuple(int(ipaddress.ip_address(t)) for t in tokens[:2]), tokens[2:]


def port(tokens):
    if tokens and tokens[0] == "eq":
        return int(PORTS.get(tokens[1], tokens[1])), tokens[2:]
    return None, tokens


def permits(rules, proto, src, sport, dst, dport, flag=""):
    """First matching rule wins; no match means the implicit deny."""
    def inside(ip, net):
        return (int(ipaddress.ip_address(ip)) | net[1]) == (net[0] | net[1])

    for rule in rules:
        action, rule_proto, *rest = rule.split()
        source, rest = address(rest)
        source_port, rest = port(rest)
        dest, rest = address(rest)
        dest_port, rest = port(rest)
        if rule_proto not in ("ip", proto) or not inside(src, source) or not inside(dst, dest):
            continue
        if source_port not in (None, sport) or dest_port not in (None, dport):
            continue
        if rest and rest[0] != flag:
            continue
        return action == "permit"
    return False


def check_design(configs, links):
    errors = []
    for a, a_port, b, b_port in links:
        sides = []
        for device, name in ((a, a_port), (b, b_port)):
            lines = configs[device].get(f"interface {name}")
            if lines is None:
                errors.append(f"{device} {name}: interface is missing")
            elif device.startswith("S"):
                sides.append((device, name, value(lines, "switchport trunk native vlan"),
                              value(lines, "switchport trunk allowed vlan")))
        if len(sides) == 2 and sides[0][2:] != sides[1][2:]:
            errors.append(f"{a} {a_port} / {b} {b_port}: native or allowed VLANs differ")

    for name, config in configs.items():
        vlans = {h.split()[1] for h in config if re.match(r"vlan \d+$", h)}
        for header, lines in config.items():
            used = value(lines, "switchport access vlan")
            if used and used not in vlans:
                errors.append(f"{name} {header}: VLAN {used} does not exist")
        for lines in config.values():
            acl = value(lines, "ip access-group ")
            if acl and f"ip access-list extended {acl.split()[0]}" not in config:
                errors.append(f"{name}: access list {acl.split()[0]} does not exist")

    trunk = configs["S1"]["interface GigabitEthernet0/1"]
    allowed = set(value(trunk, "switchport trunk allowed vlan").split(","))
    routed = {h.split(".")[1] for h, l in configs["R1"].items() if "." in h and value(l, "ip address")}
    if allowed != routed:
        errors.append(f"R1/S1: trunk carries {sorted(allowed)} but R1 routes {sorted(routed)}")

    seen = {}
    for name, config in configs.items():
        for header, lines in config.items():
            ip = value(lines, "ip address ")
            if ip:
                if ip.split()[0] in seen:
                    errors.append(f"{ip.split()[0]} is used by {seen[ip.split()[0]]} and {name}")
                seen[ip.split()[0]] = name
    return errors


def check_policy(r1):
    results = []
    for name, acl, *packet, expected in POLICY:
        got = permits(r1[f"ip access-list extended {acl}"], *packet)
        results.append((name, expected, got))
    return results


def main():
    configs = load()
    errors = check_design(configs, json.loads((ROOT / "topology.json").read_text())["links"])
    for error in errors:
        print(f"[ERROR] {error}")
    if not errors:
        print("[OK]    Trunks, VLANs, access lists and addresses are consistent")
    failed = len(errors)
    for name, expected, got in check_policy(configs["R1"]):
        failed += expected != got
        print(f"[{'OK' if expected == got else 'ERROR'}]{'   ' if expected == got else ''} "
              f"{name}: {'allowed' if got else 'blocked'}")
    print(f"{failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
