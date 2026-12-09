# PowerShell wrappers for alexa_alarm.py. Put both files in the same folder, then:
#   Import-Module .\AlexaAlarm.psm1
$script:Py = Join-Path $PSScriptRoot 'alexa_alarm.py'

function Get-AlexaDevice { py $script:Py devices }

function Get-AlexaAlarm {
    param([string]$Device)
    if ($Device) { py $script:Py alarms --device $Device } else { py $script:Py alarms }
}

function Set-AlexaAlarm {
    param(
        [Parameter(Mandatory)][string]$Device,
        [Parameter(Mandatory)][string]$Time,   # e.g. "6:30 AM"
        [string]$Date                          # optional, yyyy-MM-dd
    )
    if ($Date) { py $script:Py set --device $Device --time $Time --date $Date }
    else       { py $script:Py set --device $Device --time $Time }
}

function Remove-AlexaAlarm {
    param([Parameter(Mandatory)][string]$Id)
    py $script:Py delete --id $Id
}

function Remove-AlexaDeviceAlarms {
    param([Parameter(Mandatory)][string]$Device, [switch]$Yes)
    if ($Yes) { py $script:Py delete-all --device $Device --yes }
    else      { py $script:Py delete-all --device $Device }
}

Export-ModuleMember -Function Get-AlexaDevice, Get-AlexaAlarm, Set-AlexaAlarm, Remove-AlexaAlarm, Remove-AlexaDeviceAlarms
