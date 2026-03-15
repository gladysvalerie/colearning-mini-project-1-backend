from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo


WORKDAY_START_HOUR = 9
WORKDAY_END_HOUR = 17


def ceil_to_next_half_hour(dt: datetime) -> datetime:
    dt = dt.replace(second=0, microsecond=0)

    if dt.minute == 0 or dt.minute == 30:
        return dt

    if dt.minute < 30:
        return dt.replace(minute=30)

    dt = dt + timedelta(hours=1)
    return dt.replace(minute=0)


def build_workday_slots(
    days: int,
    tz: ZoneInfo,
    now: datetime | None = None,
) -> list[tuple[datetime, datetime]]:
    now = now or datetime.now(tz)
    slots = []

    for i in range(days):
        day = (now + timedelta(days=i)).date()

        start_dt = datetime.combine(
            day,
            time(hour=WORKDAY_START_HOUR),
            tzinfo=tz,
        )
        end_dt = datetime.combine(
            day,
            time(hour=WORKDAY_END_HOUR),
            tzinfo=tz,
        )

        if i == 0:
            start_dt = max(start_dt, ceil_to_next_half_hour(now))

        if start_dt < end_dt:
            slots.append((start_dt, end_dt))

    return slots


def subtract_busy_from_slots(
    workday_slots: list[tuple[datetime, datetime]],
    busy_intervals: list[tuple[datetime, datetime]],
) -> list[tuple[datetime, datetime]]:
    free_slots = []

    for slot_start, slot_end in workday_slots:
        current_segments = [(slot_start, slot_end)]

        for busy_start, busy_end in busy_intervals:
            next_segments = []

            for seg_start, seg_end in current_segments:
                # no overlap
                if busy_end <= seg_start or busy_start >= seg_end:
                    next_segments.append((seg_start, seg_end))
                    continue

                # left remainder
                if busy_start > seg_start:
                    next_segments.append((seg_start, busy_start))

                # right remainder
                if busy_end < seg_end:
                    next_segments.append((busy_end, seg_end))

            current_segments = next_segments

        free_slots.extend(
            (start, end) for start, end in current_segments if start < end
        )

    return free_slots


def schedule_tasks(tasks: list[dict], free_slots: list[tuple[datetime, datetime]]):
    priority_rank = {"high": 0, "medium": 1, "low": 2}

    def sort_key(task):
        due = task.get("dueDate") or datetime.max
        priority = priority_rank.get(task.get("priority", "medium"), 1)
        return (priority, due)

    sorted_tasks = sorted(tasks, key=sort_key)

    remaining_slots = free_slots[:]
    blocks = []
    unscheduled = []

    for task in sorted_tasks:
        duration = timedelta(minutes=task["durationMinutes"])
        placed = False

        for idx, (slot_start, slot_end) in enumerate(remaining_slots):
            if slot_end - slot_start >= duration:
                block_start = slot_start
                block_end = slot_start + duration

                blocks.append({
                    "taskId": str(task["_id"]),
                    "title": task["title"],
                    "start": block_start,
                    "end": block_end,
                })

                remaining_slots[idx] = (block_end, slot_end)
                placed = True
                break

        if not placed:
            unscheduled.append(str(task["_id"]))

    return blocks, unscheduled
