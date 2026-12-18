#!/usr/bin/env bash
set -euo pipefail

# Check before sending credentials to the instance.
for name in HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy; do
    if [[ -n "${!name:-}" ]]; then
        echo "Proxy configured in $name" >&2
        exit 1
    fi
done

config="$(git config --list --includes)"
if printf '%s\n' "$config" | grep -Eiq '^(url\..*\.(insteadof|pushinsteadof)|http\..*proxy|http\.proxy|remote\..*\.proxy)='; then
    echo "Git URL rewrite or proxy configured" >&2
    exit 1
fi

if grep -Eiq '^[[:space:]]*[^#[:space:]]+.*(^|[[:space:]])([[:alnum:]-]+\.)*github\.com([[:space:]#]|$)' /etc/hosts; then
    echo "GitHub override found in /etc/hosts" >&2
    exit 1
fi

for url in https://github.com/ https://api.github.com/; do
    status="$(curl -q --noproxy '*' -sS -o /dev/null -w '%{http_code}' --connect-timeout 10 --max-time 20 "$url")"
    if [[ "$status" == 3?? || "$status" == 000 ]]; then
        echo "Unexpected GitHub HTTP response: $status" >&2
        exit 1
    fi
done
