#!/bin/sh
set -e
openclaw &
sleep 5
apk add --no-cache socat
exec socat TCP-LISTEN:18789,fork,reuseaddr TCP:127.0.0.1:18789
