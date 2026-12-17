# Egress proxy, one per run. Sessions sit on an internal network and reach the
# outside only through this, and only the domains in the run's limits; plus, if the
# limits name a local model server, one relayed port to it.
FROM alpine:3.20
RUN apk add --no-cache tinyproxy socat
COPY start.sh /start.sh
ENTRYPOINT ["sh", "/start.sh"]
