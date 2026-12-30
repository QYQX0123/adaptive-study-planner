"""Deadline-aware planning and local persistence for the study planner."""
from datetime import date, timedelta
from math import ceil
from pathlib import Path
import json
import os


def make_work(topics, start, spaced=True):
    """Create work items. Exams are excluded from available study days."""
    items = []
    for index, topic in enumerate(topics):
        name = str(topic["name"]).strip()
        confidence = int(topic["confidence"])
        base = int(topic["minutes"])
        exam = date.fromisoformat(str(topic["exam"])[:10])
        due = exam - timedelta(days=1)
        if not name or not 1 <= confidence <= 5 or base <= 0 or due < start:
            raise ValueError("invalid_topic")
        if (due - start).days > 365:
            raise ValueError("date_range")
        initial = ceil(base * (1 + (5 - confidence) / 5))
        stages = [("initial", 0, initial)]
        if spaced:
            stages += [(f"review_{n}", offset, max(5, ceil(initial * 0.2)))
                       for n, offset in enumerate((1, 3, 7), 1)]
        previous = None
        previous_offset = 0
        for stage, offset, minutes in stages:
            release = min(start + timedelta(days=offset), due)
            item_id = f"{index}:{stage}"
            items.append({"id": item_id, "topic": name, "stage": stage,
                          "confidence": confidence, "release": release.isoformat(),
                          "due": due.isoformat(), "minutes": minutes,
                          "previous": previous, "gap": offset - previous_offset})
            previous, previous_offset = item_id, offset
    return items


def completed_minutes(events):
    totals = {}
    for event in events:
        key = event["item_id"]
        totals[key] = totals.get(key, 0) + int(event["minutes"])
    return totals


def schedule_work(items, events, start, daily):
    """Schedule remaining work by earliest deadline, then low confidence.

    Returns dated blocks and unscheduled minutes when deadlines/capacity conflict.
    """
    if daily <= 0:
        raise ValueError("invalid_daily")
    done = completed_minutes(events)
    remaining = {item["id"]: max(0, item["minutes"] - done.get(item["id"], 0))
                 for item in items}
    if not items:
        return [], {}
    last = max(date.fromisoformat(item["due"]) for item in items)
    if (last - start).days > 365:
        raise ValueError("date_range")
    by_id = {item["id"]: item for item in items}
    ratings = {}
    last_log = {}
    for event in sorted(events, key=lambda e: e["date"]):
        last_log[event["item_id"]] = date.fromisoformat(event["date"])
        if event.get("confidence") in range(1, 6) and event["item_id"] in by_id:
            ratings[by_id[event["item_id"]]["topic"]] = event["confidence"]
    finished = {key: last_log[key] for key in remaining
                if remaining[key] == 0 and key in last_log}
    logged_by_day = {}
    for event in events:
        logged_by_day[event["date"]] = logged_by_day.get(event["date"], 0) + int(event["minutes"])
    ordered = sorted(items, key=lambda i: (i["due"], ratings.get(i["topic"], i["confidence"]),
                                          i["release"], i["id"]))
    blocks = []
    day = start
    while day <= last and any(remaining.values()):
        iso = day.isoformat()
        available = max(0, daily - logged_by_day.get(iso, 0))
        for item in ordered:
            if not item["release"] <= iso <= item["due"]:
                continue
            previous = item.get("previous")
            if previous and (previous not in finished or
                             day < finished[previous] + timedelta(days=item.get("gap", 1))):
                continue
            while available and remaining[item["id"]]:
                minutes = min(25, available, remaining[item["id"]])
                blocks.append({"date": iso, "item_id": item["id"], "topic": item["topic"],
                               "stage": item["stage"], "minutes": minutes})
                remaining[item["id"]] -= minutes
                available -= minutes
                if remaining[item["id"]] == 0:
                    finished[item["id"]] = day
            if not available:
                break
        day += timedelta(days=1)
    return blocks, {key: value for key, value in remaining.items() if value}


def log_study(state, item_id, minutes, day):
    item = next((i for i in state["items"] if i["id"] == item_id), None)
    if item is None:
        raise ValueError("unknown_item")
    remaining = item["minutes"] - completed_minutes(state["events"]).get(item_id, 0)
    if not 0 < minutes <= remaining:
        raise ValueError("invalid_minutes")
    state["events"].append({"item_id": item_id, "minutes": int(minutes),
                            "date": day.isoformat()})


def load_state(path):
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)
