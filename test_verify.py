import copy
import json
import unittest

from verify import ROOT, check_design, check_policy, load, permits

LINKS = json.loads((ROOT / "topology.json").read_text())["links"]


class LabTests(unittest.TestCase):
    def setUp(self):
        self.configs = load()

    def test_design_is_consistent(self):
        self.assertEqual(check_design(self.configs, LINKS), [])

    def test_policy_is_respected(self):
        for name, expected, got in check_policy(self.configs["R1"]):
            with self.subTest(name):
                self.assertEqual(got, expected)

    def test_native_vlan_mismatch_is_found(self):
        broken = copy.deepcopy(self.configs)
        port = broken["S2"]["interface GigabitEthernet0/1"]
        port[port.index("switchport trunk native vlan 999")] = "switchport trunk native vlan 1"
        self.assertTrue(any("native" in e for e in check_design(broken, LINKS)))

    def test_duplicate_address_is_found(self):
        broken = copy.deepcopy(self.configs)
        port = broken["S2"]["interface Vlan99"]
        port[0] = "ip address 192.168.99.11 255.255.255.0"
        self.assertTrue(any("192.168.99.11" in e for e in check_design(broken, LINKS)))

    def test_rule_order_matters(self):
        rules = ["deny ip any any", "permit tcp any any eq 80"]
        self.assertFalse(permits(rules, "tcp", "10.0.0.1", 1, "10.0.0.2", 80))


if __name__ == "__main__":
    unittest.main()
