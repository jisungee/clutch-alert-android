"""Validate updated game assets and optionally the bytes in an APK. Standard library only."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "app/src/main/assets/games"
EXPECTED = json.loads((ROOT / "app/src/test/resources/real-game-hashes.json").read_text(encoding="utf-8"))

def check(condition, message):
    if not condition:
        raise SystemExit(message)

def seconds(value):
    parts = list(map(int, value.split(":")))
    if len(parts) == 2:
        parts.append(0)
    return parts[0] * 3600 + parts[1] * 60 + parts[2]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path)
    args = parser.parse_args()
    catalog = json.loads((ASSETS / "catalog.json").read_text(encoding="utf-8"))
    names = [x["file"] for x in catalog]
    check(len(names) == 10 and set(names) == set(EXPECTED), "Catalog mismatch")
    check({p.name for p in ASSETS.glob("*.json")} == set(names) | {"catalog.json"}, "Unexpected asset JSON")
    ids = set()
    teams = set()
    total = 0
    for entry in catalog:
        name = entry["file"]
        data = (ASSETS / name).read_bytes()
        check(hashlib.sha256(data).hexdigest() == EXPECTED[name], f"{name}: hash mismatch")
        check(data == (ROOT / "game-data-original" / name).read_bytes(), f"{name}: original mismatch")
        game = json.loads(data)
        info, events = game["game_info"], game["events"]
        check(info["game_id"] not in ids, f"{name}: duplicate ID")
        ids.add(info["game_id"])
        check(info["winner"] == entry["preparedForTeamId"] and info["date"] == entry["date"], f"{name}: catalog metadata mismatch")
        teams.add(info["winner"])
        start, end = seconds(info["actual_start_kst"]), seconds(info["actual_end_kst"])
        duration = info["game_duration_sec"]
        check((end-start) % 86400 == duration == info["game_duration_minutes"]*60, f"{name}: duration mismatch")
        elapsed = 0
        for i, event in enumerate(events, 1):
            check(event["event_id"] == i and event["delay_sec"] >= 0, f"{name}: bad event {i}")
            elapsed += event["delay_sec"]
            check(elapsed == event["elapsed_sec"] == (seconds(event["timestamp"])-start) % 86400, f"{name}: event time mismatch {i}")
        check(events[0]["event_type"] == "GAME_START" and events[0]["delay_sec"] == 0, f"{name}: bad start")
        check(events[-1]["event_type"] == "GAME_END" and events[-1]["score"] == info["final_score"], f"{name}: bad end")
        check(elapsed == duration, f"{name}: accumulated delay mismatch")
        cursor = start
        half_total = 0
        for half in info["half_inning_timings"]:
            check(seconds(half["start_kst"]) == cursor, f"{name}: half-inning gap")
            cursor = seconds(half["end_kst"])
            check((cursor-seconds(half["start_kst"])) % 86400 == half["duration_sec"], f"{name}: half-inning duration mismatch")
            half_total += half["duration_sec"]
        check(cursor == end and half_total == duration, f"{name}: half-inning total mismatch")
        total += len(events)
        print(f"OK {name}: {len(events)} events, {duration}s")
    check(len(teams) == 10 and total == 374, "Team/event count mismatch")
    if args.apk:
        with ZipFile(args.apk) as apk:
            actual = {n for n in apk.namelist() if n.startswith("assets/games/") and n.endswith(".json")}
            check(actual == {"assets/games/"+n for n in names+["catalog.json"]}, "APK game files mismatch")
            for name in names+["catalog.json"]:
                check(apk.read("assets/games/"+name) == (ASSETS/name).read_bytes(), f"APK bytes mismatch: {name}")
        print("APK asset bytes verified")
    print("PASS: 10 teams, 10 games, 374 events; all timing and source hashes verified")

if __name__ == "__main__":
    main()
