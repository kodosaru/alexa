"""Control Echo alarms from your PC using python-amazon-echo (unofficial Alexa API).

Usage:
  py alexa_alarm.py devices
  py alexa_alarm.py alarms [--device NAME]
  py alexa_alarm.py set --device NAME --time "6:30 AM" [--date 2026-12-10]
  py alexa_alarm.py delete --id NOTIFICATION_ID
  py alexa_alarm.py delete-all --device NAME [--yes]

First run `amazon-echo login` once to sign in; credentials are kept in
~/.config/amazon-echo/credentials.json
"""
import argparse, asyncio, inspect, json, sys
from datetime import datetime, timedelta
from pathlib import Path
from amazon_echo import AmazonEchoClient, Credentials

CRED = Path.home() / ".config" / "amazon-echo" / "credentials.json"


def save(c: Credentials) -> None:
    CRED.write_text(json.dumps(c.to_dict()))


def find_device(devices, name):
    matches = [d for d in devices if name.lower() in (d.name or "").lower()]
    if not matches:
        sys.exit(f"No device matches '{name}'. Run: py alexa_alarm.py devices")
    if len(matches) > 1:
        sys.exit("Several devices match: " + ", ".join(d.name for d in matches))
    return matches[0]


def when(time_text, date_text):
    t = datetime.strptime(time_text.strip().upper(), "%I:%M %p").time()
    if date_text:
        return datetime.combine(datetime.strptime(date_text, "%Y-%m-%d").date(), t)
    now = datetime.now()
    dt = datetime.combine(now.date(), t)
    return dt if dt > now else dt + timedelta(days=1)  # next occurrence


def show(obj):
    data = obj if isinstance(obj, dict) else getattr(obj, "__dict__", {"value": str(obj)})
    return {k: str(v) for k, v in data.items() if not k.startswith("_")}


def print_alarm(alarm, device_name):
    print(f"Device: {device_name}")
    print(f"Time:   {alarm.when.strftime('%Y-%m-%d %I:%M %p %z').strip() if alarm.when else 'Unknown'}")
    print(f"Status: {alarm.status}")
    print(f"Repeat: {alarm.recurrence or 'None'}")
    if alarm.label:
        print(f"Label:  {alarm.label}")
    if alarm.sound:
        print(f"Sound:  {alarm.sound}")
    print(f"ID:     {alarm.id}\n")


async def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("devices")
    a = sub.add_parser("alarms"); a.add_argument("--device")
    s = sub.add_parser("set"); s.add_argument("--device", required=True)
    s.add_argument("--time", required=True); s.add_argument("--date")
    d = sub.add_parser("delete"); d.add_argument("--id", required=True)
    bulk = sub.add_parser("delete-all", help="delete all alarms on one device")
    bulk.add_argument("--device", required=True)
    bulk.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    args = p.parse_args()

    if not CRED.exists():
        sys.exit("Not signed in. Run: amazon-echo login")
    creds = Credentials.from_dict(json.loads(CRED.read_text()))

    async with AmazonEchoClient(creds, on_credentials_update=save) as client:
        devices = await client.get_devices()

        if args.cmd == "devices":
            for dev in devices:
                print(f"{dev.name:30} {dev.model or '':15} {'online' if dev.online else 'offline'}  {dev.serial}")

        elif args.cmd == "alarms":
            items = await client.get_notifications()
            serial = find_device(devices, args.device).serial if args.device else None
            names = {dev.serial: dev.name for dev in devices}
            alarms = [n for n in items if n.kind in ("alarm", "music_alarm")
                      and (serial is None or n.device_serial == serial)]
            if not alarms:
                print("No alarms found.")
            for n in alarms:
                print_alarm(n, names.get(n.device_serial) or n.device_serial)

        elif args.cmd == "set":
            dev = find_device(devices, args.device)
            at = when(args.time, args.date)
            params = inspect.signature(client.create_alarm).parameters
            try:
                result = await client.create_alarm(dev, at)
            except TypeError as e:
                sys.exit(f"create_alarm signature differs in your library version: {params}\n{e}")
            print("Alarm set:")
            print_alarm(result, dev.name)

        elif args.cmd == "delete":
            items = await client.get_notifications()
            target = next((n for n in items if args.id in json.dumps(show(n))), None)
            if not target:
                sys.exit(f"No alarm with id {args.id}")
            await client.delete_notification(target)
            print("Alarm deleted.")

        elif args.cmd == "delete-all":
            if not args.device.strip():
                sys.exit("Device name cannot be empty.")
            dev = find_device(devices, args.device)
            items = await client.get_notifications()
            alarms = [n for n in items if n.kind in ("alarm", "music_alarm")
                      and n.device_serial == dev.serial]
            if not alarms:
                print(f"No alarms found on {dev.name}.")
                return
            if not args.yes:
                try:
                    answer = input(f"Delete {len(alarms)} alarm(s) on {dev.name}? Type yes to confirm: ")
                except EOFError:
                    sys.exit("Confirmation unavailable; no alarms deleted. Use --yes to confirm non-interactively.")
                if answer.strip().lower() != "yes":
                    print("Cancelled; no alarms deleted.")
                    return
            for alarm in alarms:
                await client.delete_notification(alarm)
                print(f"Deleted alarm: {alarm.id}", flush=True)
            print(f"Deleted {len(alarms)} alarm(s) on {dev.name}.")

if __name__ == "__main__":
    asyncio.run(main())
