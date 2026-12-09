#!/usr/bin/env bash
# Run: bash AlexaAlarm.sh devices
# Or source this file to use the Get-AlexaDevice, Get-AlexaAlarm,
# Set-AlexaAlarm, Remove-AlexaAlarm, and Remove-AlexaDeviceAlarms functions.
# Set ALEXA_PYTHON to select a Python interpreter with python-amazon-echo installed.

_alexa_script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"

_alexa_run() {
    local python script python_os
    script="${_alexa_script_dir}/alexa_alarm.py"
    if [[ -n ${ALEXA_PYTHON:-} ]]; then
        python=$ALEXA_PYTHON
    elif [[ $(uname -s) == CYGWIN* && -n ${LOCALAPPDATA:-} ]]; then
        python="$(cygpath -u "$LOCALAPPDATA")/Programs/Python/Python314/python.exe"
    else
        python=python3
    fi

    if [[ $(uname -s) == CYGWIN* ]]; then
        python_os=$("$python" -c 'import os; print(os.name)') || return
        python_os=${python_os%$'\r'}
        if [[ $python_os == nt ]]; then
            script=$(cygpath -w "$script") || return
        fi
    fi
    "$python" "$script" "$@"
}

Get-AlexaDevice() {
    _alexa_run devices "$@"
}

Get-AlexaAlarm() {
    if (( $# > 1 )); then
        printf 'Usage: Get-AlexaAlarm [device]\n' >&2
        return 2
    fi
    if (( $# == 1 )); then
        _alexa_run alarms --device "$1"
    else
        _alexa_run alarms
    fi
}

Set-AlexaAlarm() {
    if (( $# < 2 || $# > 3 )); then
        printf 'Usage: Set-AlexaAlarm device time [date]\n' >&2
        return 2
    fi
    if (( $# == 3 )); then
        _alexa_run set --device "$1" --time "$2" --date "$3"
    else
        _alexa_run set --device "$1" --time "$2"
    fi
}

Remove-AlexaAlarm() {
    if (( $# != 1 )); then
        printf 'Usage: Remove-AlexaAlarm id\n' >&2
        return 2
    fi
    _alexa_run delete --id "$1"
}

Remove-AlexaDeviceAlarms() {
    if (( $# < 1 || $# > 2 )) || [[ $# -eq 2 && $2 != --yes ]]; then
        printf 'Usage: Remove-AlexaDeviceAlarms device [--yes]\n' >&2
        return 2
    fi
    local device=$1
    shift
    _alexa_run delete-all --device "$device" "$@"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    _alexa_run "$@"
fi
