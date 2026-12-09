import io
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import alexa_alarm


class AlarmOutputTests(unittest.IsolatedAsyncioTestCase):
    async def test_set_confirmation_uses_created_alarm_fields(self):
        alarm = SimpleNamespace(
            when=datetime(2026, 12, 9, 9, 0, tzinfo=timezone(timedelta(hours=-5))),
            status="ON", recurrence=None, label=None, sound="simple", id="alarm-123",
        )
        device = SimpleNamespace(name="Guest Bedroom Echo", serial="device-123")
        client = MagicMock()
        client.get_devices = AsyncMock(return_value=[device])
        client.create_alarm = AsyncMock(return_value=alarm)
        context = MagicMock()
        context.__aenter__ = AsyncMock(return_value=client)
        context.__aexit__ = AsyncMock(return_value=False)
        output = io.StringIO()
        argv = ["alexa_alarm.py", "set", "--device", "Guest Bedroom Echo",
                "--time", "9:00 AM", "--date", "2026-12-09"]
        with patch.object(sys, "argv", argv), patch.object(alexa_alarm, "CRED") as cred, \
             patch.object(alexa_alarm, "Credentials"), \
             patch.object(alexa_alarm, "AmazonEchoClient", return_value=context), \
             redirect_stdout(output):
            cred.exists.return_value = True
            cred.read_text.return_value = "{}"
            await alexa_alarm.main()
        client.create_alarm.assert_awaited_once_with(device, datetime(2026, 12, 9, 9, 0))
        self.assertEqual(output.getvalue(),
                         "Alarm set:\nDevice: Guest Bedroom Echo\n"
                         "Time:   2026-12-09 09:00 AM -0500\n"
                         "Status: ON\nRepeat: None\nSound:  simple\nID:     alarm-123\n\n")

    def test_summary_handles_missing_optional_fields(self):
        alarm = SimpleNamespace(when=None, status="OFF", recurrence="DAILY",
                                label=None, sound=None, id="alarm-456")
        output = io.StringIO()
        with redirect_stdout(output):
            alexa_alarm.print_alarm(alarm, "Bedroom")
        self.assertEqual(output.getvalue(),
                         "Device: Bedroom\nTime:   Unknown\nStatus: OFF\n"
                         "Repeat: DAILY\nID:     alarm-456\n\n")


class DeleteDeviceAlarmsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.device = SimpleNamespace(name="Bedroom", serial="serial-1")
        self.regular = SimpleNamespace(id="alarm-1", kind="alarm", device_serial="serial-1")
        self.music = SimpleNamespace(id="alarm-2", kind="music_alarm", device_serial="serial-1")
        self.other = SimpleNamespace(id="alarm-3", kind="alarm", device_serial="serial-2")
        self.timer = SimpleNamespace(id="timer-1", kind="timer", device_serial="serial-1")
        self.client = MagicMock()
        self.client.get_devices = AsyncMock(return_value=[self.device])
        self.client.get_notifications = AsyncMock(return_value=[self.regular, self.music, self.other, self.timer])
        self.client.delete_notification = AsyncMock()
        context = MagicMock()
        context.__aenter__ = AsyncMock(return_value=self.client)
        context.__aexit__ = AsyncMock(return_value=False)
        self.enterContext(patch.object(alexa_alarm, "AmazonEchoClient", return_value=context))
        self.enterContext(patch.object(alexa_alarm, "Credentials"))
        cred = self.enterContext(patch.object(alexa_alarm, "CRED"))
        cred.exists.return_value = True
        cred.read_text.return_value = "{}"
        self.output = self.enterContext(redirect_stdout(io.StringIO()))

    async def invoke(self, *args):
        with patch.object(sys, "argv", ["alexa_alarm.py", "delete-all", *args]):
            await alexa_alarm.main()

    async def test_confirmation_deletes_only_selected_devices_alarms(self):
        with patch("builtins.input", return_value="yes") as confirm:
            await self.invoke("--device", "Bedroom")
        confirm.assert_called_once_with("Delete 2 alarm(s) on Bedroom? Type yes to confirm: ")
        self.assertEqual(self.client.delete_notification.await_args_list,
                         [unittest.mock.call(self.regular), unittest.mock.call(self.music)])
        self.assertIn("Deleted 2 alarm(s) on Bedroom.", self.output.getvalue())

    async def test_yes_skips_prompt(self):
        with patch("builtins.input") as confirm:
            await self.invoke("--device", "Bedroom", "--yes")
        confirm.assert_not_called()
        self.assertEqual(self.client.delete_notification.await_count, 2)

    async def test_cancel_and_missing_confirmation_delete_nothing(self):
        with patch("builtins.input", return_value="no"):
            await self.invoke("--device", "Bedroom")
        self.assertIn("Cancelled; no alarms deleted.", self.output.getvalue())
        with patch("builtins.input", side_effect=EOFError):
            with self.assertRaisesRegex(SystemExit, "Confirmation unavailable"):
                await self.invoke("--device", "Bedroom")
        self.client.delete_notification.assert_not_awaited()

    async def test_empty_and_ambiguous_names_do_not_delete(self):
        with self.assertRaisesRegex(SystemExit, "Device name cannot be empty"):
            await self.invoke("--device", "  ", "--yes")
        self.client.get_devices.return_value.append(SimpleNamespace(name="Bedroom Two", serial="serial-2"))
        with self.assertRaisesRegex(SystemExit, "Several devices match"):
            await self.invoke("--device", "Bedroom", "--yes")
        self.client.delete_notification.assert_not_awaited()
        self.client.get_notifications.assert_not_awaited()

    async def test_no_matching_alarms_does_not_prompt(self):
        self.client.get_notifications.return_value = [self.other, self.timer]
        with patch("builtins.input") as confirm:
            await self.invoke("--device", "Bedroom")
        confirm.assert_not_called()
        self.client.delete_notification.assert_not_awaited()
        self.assertIn("No alarms found on Bedroom.", self.output.getvalue())

    async def test_failure_stops_and_reports_prior_deletion(self):
        self.client.delete_notification.side_effect = [None, RuntimeError("network failure")]
        with self.assertRaisesRegex(RuntimeError, "network failure"):
            await self.invoke("--device", "Bedroom", "--yes")
        self.assertIn("Deleted alarm: alarm-1", self.output.getvalue())
        self.assertNotIn("Deleted alarm: alarm-2", self.output.getvalue())
        self.assertNotIn("Deleted 2 alarm(s)", self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
