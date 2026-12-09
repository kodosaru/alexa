# alexa
Scripts to control Alexa remotely via the Amazon API

List alarms in Bash with `./AlexaAlarm.sh alarms`, or filter by device with
`./AlexaAlarm.sh alarms --device 'Guest Bedroom Echo'`. The summary includes the
alarm's date and time, UTC offset when available, status, repeat rule, and ID.
Use the ID with `./AlexaAlarm.sh delete --id 'ID'` to delete an alarm.
