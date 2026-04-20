from icalendar import Calendar, Event, Alarm
from datetime import timedelta
from pathlib import Path
from urllib.request import urlopen, Request
import sys

# === KONFIGURÁCIA ===
SOURCE_ICS_URL = "https://www.chorvatskygrob.sk/kalendar/iCalFeed"
OUTPUT_FILE = "public/calendar.ics"

# Príklad podmienky – vyhoď udalosti, ktorých názov obsahuje tieto slová:
EXCLUDE_KEYWORDS = ["test", "dočasné", "zrušené"]


def download_ics(url: str) -> bytes:
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (GitHub Actions Calendar Bot)"
        },
    )
    with urlopen(req, timeout=60) as response:
        return response.read()

def should_keep_event(event: Event) -> bool:
    """Určí, či sa má udalosť zachovať."""
    summary = str(event.get('summary', '')).lower()
    """for word in EXCLUDE_KEYWORDS:
        if word.lower() in summary:
            return False"""
    if event.get('location', '') == "Pôvodná časť":
        return False
    if summary.find("f52") >= 0:
        return False
    if summary.find("f26") >= 0:
        return False
    if summary.find("f6") >= 0:
        return False
    return True


def add_alarm_to_event(event: Event):
    """Pridá upozornenie 12 hodín pred."""
    alarm = Alarm()
    alarm.add('action', 'DISPLAY')
    alarm.add('description', 'Reminder')
    alarm.add('trigger', timedelta(hours=-12))
    event.add_component(alarm)


def main():
    output_path = Path(OUTPUT_FILE)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    raw_ics = download_ics(SOURCE_ICS_URL)
    cal = Calendar.from_ical(raw_ics)

    new_cal = Calendar()
    for k, v in cal.items():
        new_cal.add(k, v)

    kept_count = 0
    removed_count = 0

    for component in cal.walk():
        if component.name == "VEVENT":
            if should_keep_event(component):
                # Vymaž existujúce pripomienky, ak nejaké sú
                for sub in list(component.subcomponents):
                    if sub.name == "VALARM":
                        component.subcomponents.remove(sub)

                add_alarm_to_event(component)
                new_cal.add_component(component)
                kept_count += 1
            else:
                removed_count += 1
        elif component.name not in ["VCALENDAR", "VEVENT"]:
            new_cal.add_component(component)

    # Uloženie nového súboru
    with open(OUTPUT_FILE, 'wb') as f:
        f.write(new_cal.to_ical())

    print(f"Downloaded from: {SOURCE_ICS_URL}")
    print(f"Kept: {kept_count}")
    print(f"Removed: {removed_count}")
    print(f"Output: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        SOURCE_ICS_URL = sys.argv[1]
    if len(sys.argv) > 2:
        OUTPUT_FILE = sys.argv[2]
    main()