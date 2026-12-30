"""Check record, series and fetch metadata contracts against generated fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


class ContractTests(unittest.TestCase):
    def assert_disjoint(self, basic, extended, path=""):
        for key in basic.keys() & extended.keys():
            field = path + key
            self.assertIsInstance(basic[key], dict, field)
            self.assertIsInstance(extended[key], dict, field)
            self.assert_disjoint(basic[key], extended[key], field + ".")

    def assert_fields(self, record, contract, required=False):
        self.assertFalse(record.keys() - contract.keys())
        if required:
            self.assertEqual(record.keys(), contract.keys())
        for key, value in record.items():
            if isinstance(contract[key], dict):
                self.assert_fields(value, contract[key], required)

    def test_definitions_and_examples(self):
        basic = read("weather-data-basic.json")
        extended = read("weather-data-extended.json")
        self.assert_disjoint(basic, extended)
        self.assert_fields(read("weather-data-basic.example.json"), basic, required=True)
        self.assert_fields(read("weather-data-extended.example.json"), extended)

    def test_research_fields_are_extended_only(self):
        basic = read("weather-data-basic.json")
        extended = read("weather-data-extended.json")
        self.assertNotIn("forecast", basic)
        self.assertNotIn("uncertainty", basic)
        self.assertIn("ensemble_member", extended["forecast"])
        self.assertIn("percentile", extended["forecast"])
        self.assertIn("temperature_c", extended["uncertainty"])
        self.assertIn("precipitation_exceedance", extended["uncertainty"])

    def assert_extension(self, original, enriched, extra):
        self.assertFalse(enriched.keys() - original.keys() - extra.keys())
        for key, value in original.items():
            if isinstance(value, dict):
                self.assert_extension(value, enriched[key], extra.get(key, {}))
            else:
                self.assertEqual(value, enriched[key])
        self.assert_fields({k: enriched[k] for k in enriched.keys() - original.keys()}, extra)

    def test_fetch_archive(self):
        contract = read("weather-meta.json")
        self.assertEqual(contract["fetch"], {
            k: v for k, v in read("weather-series.json")["fetch"].items() if k != "parser_version"
        })
        with tempfile.TemporaryDirectory() as directory:
            for profile in ("basic", "extended"):
                root = Path(directory) / profile
                command = [sys.executable, str(ROOT / "fixtures/generate.py"), "--with-meta", str(root)]
                if profile == "extended":
                    command.append("--extended")
                subprocess.run(command, check=True)
                paths = sorted(root.glob("raw/*/*.meta.json"))
                self.assertEqual(len(paths), 4)
                self.assertEqual(read(root / "raw/mock-stations/20261201T000000Z-0001.meta.json"),
                                 read("weather-meta.example.json"))
                count = 0
                fetch_ids = set()
                for path in paths:
                    meta = read(path)
                    self.assert_fields(meta, contract, required=True)
                    fetch, request = meta["fetch"], meta["request"]
                    for group in ("locations", "variables"):
                        self.assertTrue(request[group])
                        for entry in request[group]:
                            self.assert_fields(entry, contract["request"][group][0], required=True)
                    raw = root / meta["raw_payload_ref"]
                    self.assertEqual(path, raw.with_suffix(".meta.json"))
                    self.assertEqual(raw.stem, fetch["fetch_id"])
                    stamp = meta["fetched_at"].replace("-", "").replace(":", "")
                    self.assertRegex(raw.stem, rf"^{stamp}-[0-9]{{4,}}$")
                    self.assertNotIn(raw.stem, fetch_ids)
                    fetch_ids.add(raw.stem)
                    self.assertEqual(raw.stat().st_size, fetch["response_size_bytes"])
                    self.assertNotIn("?", fetch["endpoint"])
                    if profile == "extended":
                        for file in (raw, path):
                            original = Path(directory) / "basic" / file.relative_to(root)
                            self.assertEqual(file.read_bytes(), original.read_bytes())
                    batch = read(root / "normalized" / profile / meta["provider"] / raw.name)
                    self.assertTrue(batch["fetch"].pop("parser_version"))
                    self.assertEqual(batch["fetch"], fetch)
                    rows = read(raw)["rows"]
                    self.assertEqual(len(rows), len(batch["weather-data"]))
                    for row, item in zip(rows, batch["weather-data"]):
                        count += 1
                        self.assertIn("ground_temperature_c", row["metrics"])
                        self.assertEqual("ground_temperature_c" in item["metrics"], profile == "extended")
                        self.assertEqual(item["raw_payload_ref"], meta["raw_payload_ref"])
                        self.assertEqual(item["acquisition_mode"], meta["acquisition_mode"])
                        self.assertEqual(item["source"]["provider"], meta["provider"])
                        self.assertEqual(item["timestamps"]["fetched_at"], meta["fetched_at"])
                        self.assertLessEqual(request["start_at"], item["timestamps"]["valid_at"])
                        self.assertLessEqual(item["timestamps"]["valid_at"], request["end_at"])
                self.assertEqual(count, 14)

    def test_generator_profiles(self):
        basic = read("weather-data-basic.json")
        extended = read("weather-data-extended.json")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "series.json"
            command = [sys.executable, str(ROOT / "fixtures/generate.py"), str(output)]
            for flags, count in [([], 14), (["--no-missing-data"], 16)]:
                profiles = []
                for option, suffix in [([], ""), (["--extended"], "-extended")]:
                    subprocess.run(command + flags + option, check=True)
                    data = read(output)
                    if not flags:
                        self.assertEqual(data, read(f"fixtures/weather-series{suffix}.example.json"))
                    self.assertFalse(data.keys() - read("weather-series.json").keys())
                    self.assertEqual(data["schema_version"], "1.2")
                    self.assertEqual(len(data["weather-data"]), count)
                    profiles.append(data["weather-data"])
                for original, enriched in zip(*profiles):
                    self.assert_fields(original, basic, required=True)
                    self.assert_extension(original, enriched, extended)
                    self.assertIn("quality", enriched)
                    self.assertEqual("uncertainty" in enriched, original["record_type"] == "forecast")
                    for path in enriched["quality"]["missing_fields"]:
                        value = enriched
                        for key in path.split("."):
                            value = value[key]
                        self.assertIsNone(value)


if __name__ == "__main__":
    unittest.main()
