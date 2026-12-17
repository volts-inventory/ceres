# $ALLOW: space-separated domains; each also allows its subdomains.
: > /tmp/filter
for d in $ALLOW; do echo "(^|\.)$(echo "$d" | sed 's/\./\\./g')\$" >> /tmp/filter; done
cat > /tmp/tinyproxy.conf <<CONF
Port 8888
Listen 0.0.0.0
Timeout 600
MaxClients 200
LogLevel Connect
Filter "/tmp/filter"
FilterDefaultDeny Yes
FilterURLs Off
FilterExtended On
ConnectPort 443
ConnectPort 80
CONF
# $LOCAL (host:port): the user's local model server. Relay only that one address.
if [ -n "$LOCAL" ]; then socat "TCP-LISTEN:${LOCAL_PORT:-11434},fork,reuseaddr" "TCP:$LOCAL" & fi
exec tinyproxy -d -c /tmp/tinyproxy.conf
