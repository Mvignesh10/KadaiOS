#!/bin/sh
set -eu

BACKEND_URL=${BACKEND_URL-http://backend:8000}
case "$BACKEND_URL" in
    *[!a-zA-Z0-9._:/-]*)
        echo "BACKEND_URL contains invalid characters" >&2
        exit 1
        ;;
esac
if ! printf '%s\n' "$BACKEND_URL" | grep -Eq '^http://([a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?\.)*[a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?:[1-9][0-9]{0,4}$' ||
    [ "${BACKEND_URL##*:}" -gt 65535 ]; then
    echo "BACKEND_URL must be an HTTP origin with an explicit port (1-65535)" >&2
    exit 1
fi

BACKEND_RESOLVERS=$(awk '
    $1 == "nameserver" {
        if ($2 ~ /^[0-9.]+$/) printf "%s ", $2
        else if ($2 ~ /^[0-9a-fA-F:.]+$/ && $2 ~ /:/) printf "[%s] ", $2
    }
' /etc/resolv.conf)
if [ -z "$BACKEND_RESOLVERS" ]; then
    echo "No usable DNS nameserver in /etc/resolv.conf" >&2
    exit 1
fi

export BACKEND_URL BACKEND_RESOLVERS
envsubst '${BACKEND_URL} ${BACKEND_RESOLVERS}' \
    < /etc/nginx/kadaios.conf.template > /etc/nginx/conf.d/default.conf
