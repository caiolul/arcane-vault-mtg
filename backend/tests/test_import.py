import unittest
from app.main import parse_inventory_csv


class ImportCsvTest(unittest.TestCase):
    def test_merges_same_card_in_same_folder_case_insensitively(self):
        raw = "folder_name,card_name,quanttity\nPasta,Abrade,1\npasta,abrade,2\nPasta,Counterspell,4\n"
        items, source_rows, merged = parse_inventory_csv(raw)
        self.assertEqual(source_rows, 3)
        self.assertEqual(merged, 1)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].quantity, 3)

    def test_keeps_same_card_in_different_folders(self):
        raw = "folder_name,card_name,quanttity\nA,Rancor,1\nB,Rancor,2\n"
        items, _, merged = parse_inventory_csv(raw)
        self.assertEqual(len(items), 2)
        self.assertEqual(merged, 0)


if __name__ == "__main__":
    unittest.main()
