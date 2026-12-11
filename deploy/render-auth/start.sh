#!/bin/sh
# Render login gate: start the engine on localhost + nginx in front.
# Fails closed: without GATE_USER and GATE_PASSWORD, exit instead of
# running the engine open.
set -eu

: "${PORT:=10000}"

if [ -z "${GATE_USER:-}" ] || [ -z "${GATE_PASSWORD:-}" ]; then
  echo "FATAL: set GATE_USER and GATE_PASSWORD in Render env vars (login gate credentials)." >&2
  exit 1
fi

# Render mounts /tmp fresh at runtime, so the dirs baked into the image
# do not exist here — create them on every start.
mkdir -p /tmp/nginx/client-body /tmp/nginx/proxy /tmp/nginx/fastcgi \
         /tmp/nginx/uwsgi /tmp/nginx/scgi

# Password file for nginx basic auth (rebuilt on every container start,
# so rotating the password is just a Render env change + redeploy).
htpasswd -nbB "$GATE_USER" "$GATE_PASSWORD" > /tmp/nginx/.htpasswd
chmod 600 /tmp/nginx/.htpasswd

# nginx.conf template -> live config with Render's port.
sed "s/__PORT__/${PORT}/g" /opt/render-auth/nginx.conf > /tmp/nginx/nginx.conf

# Engine on localhost only (5565); nginx is the only way in.
cd /opt/rocketride
./engine ./ai/eaas.py --host=127.0.0.1 &

# Keep the chat pipeline warm so /chat answers in seconds.
# (First pipeline start after a restart takes minutes on free CPU.)
/opt/render-auth/venv/bin/python /opt/render-auth/warmup.py &

# nginx in the foreground (tini is PID 1 and reaps children).
# (No -e flag: Ubuntu's nginx 1.18 does not support it.)
exec nginx -c /tmp/nginx/nginx.conf -g "daemon off;"
