# Render login gate for the RocketRide engine (free tier, Rs 0).
# Same 3.6.0 engine image + nginx in front: basic auth on everything
# except /version (health checks + keep-alive pinger stay open).
FROM ghcr.io/rocketride-org/rocketride-engine:3.6.0

USER root

# nginx (reverse proxy + basic auth + rate limiting) and apache2-utils
# (htpasswd, for building the password file from env vars at startup).
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx apache2-utils \
    && rm -rf /var/lib/apt/lists/*

# Gate config + start script. nginx.conf is a template: __PORT__ is
# replaced with Render's $PORT by start.sh (Render sets $PORT itself).
COPY deploy/render-auth/nginx.conf /opt/render-auth/nginx.conf
COPY deploy/render-auth/start.sh /opt/render-auth/start.sh
COPY deploy/render-auth/chat.html /opt/render-auth/chat.html
COPY deploy/render-auth/rocketride.js /opt/render-auth/rocketride.js
RUN chmod +x /opt/render-auth/start.sh \
    && mkdir -p /tmp/nginx/client-body /tmp/nginx/proxy /tmp/nginx/fastcgi /tmp/nginx/uwsgi /tmp/nginx/scgi \
    && chown -R rocketride:rocketride /opt/render-auth /tmp/nginx

# nginx runs as the rocketride user (uid 1000), like the engine.
USER rocketride

# tini (already in the base image) is PID 1; start.sh runs engine + nginx.
ENTRYPOINT ["/usr/bin/tini", "--", "/opt/render-auth/start.sh"]
