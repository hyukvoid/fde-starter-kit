#!/usr/bin/env bash
set -u

printf '%-9s %-12s %s\n' 'TOOL' 'STATUS' 'VERSION'
for tool in python3 uv ruff pytest git docker claude; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        printf '%-9s %-12s %s\n' "$tool" 'MISSING' '-'
    elif version=$(timeout 5s "$tool" --version 2>&1); then
        printf '%-9s %-12s %s\n' "$tool" 'OK' "${version%%$'\n'*}"
    else
        printf '%-9s %-12s %s\n' "$tool" 'ERROR' "${version%%$'\n'*}"
    fi
done
