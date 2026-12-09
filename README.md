# alexa
Scripts to control Alexa remotely via the Amazon API

List alarms in Bash with `./AlexaAlarm.sh alarms`, or filter by device with
`./AlexaAlarm.sh alarms --device 'Guest Bedroom Echo'`. The summary includes the
alarm's date and time, UTC offset when available, status, repeat rule, and ID.
The `set` command prints the same summary when an alarm is created. Use the ID
with `./AlexaAlarm.sh delete --id 'ID'` to delete an alarm.

To delete all regular and music alarms on one device, including disabled alarms,
run `./AlexaAlarm.sh delete-all --device 'Guest Bedroom Echo'` and type `yes`
at the confirmation prompt. Add `--yes` for non-interactive use. The command
prints each successful deletion; if a deletion fails, it stops, leaving any
remaining alarms untouched. Timers and reminders are not deleted.
