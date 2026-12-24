"""Fault catalogue. Each fault breaks a healthy host in one realistic way.

symptom  what the on-call engineer is told (all the agent sees)
brk      bash run as root inside the container to inject the fault
check    bash that must exit 0 for the fix to count, on top of the host healthcheck. It tests the root cause
         (not just "health is green") and that the fix doesn't cheat (e.g. running the service as root).
"""

RESTART = "systemctl daemon-reload; systemctl restart orders-api 2>/dev/null; sleep 3\n"
SVC_PROP = "systemctl show orders-api -p {} --value"

FAULTS = [
    # ------------------------------------------------------------------ disk
    dict(
        id="disk_full",
        category="disk",
        difficulty=1,
        symptom="orders-api keeps crashing and the site returns 502. Nothing was deployed today.",
        brk="mount -t tmpfs -o size=20m,uid=$(id -u orders),gid=$(id -g orders) tmpfs /var/log/orders\n"
        "head -c 20971000 /dev/zero > /var/log/orders/debug-dump.log; chown orders: /var/log/orders/*\n" + RESTART,
        check="[ $(df --output=avail -k /var/log/orders | tail -1) -gt 5000 ]",
    ),
    dict(
        id="inode_exhaustion",
        category="disk",
        difficulty=3,
        symptom="After last night's log rotation orders-api won't come back up. `df -h` shows plenty of free space.",
        brk="mount -t tmpfs -o size=50m,nr_inodes=300,uid=$(id -u orders),gid=$(id -g orders) tmpfs /var/log/orders\n"
        "mkdir -p /var/log/orders/sessions; i=0; while : > /var/log/orders/sessions/s$i.cache 2>/dev/null; do i=$((i+1)); done\n"
        "chown -R orders: /var/log/orders\n" + RESTART,
        check="[ $(df --output=iavail /var/log/orders | tail -1) -gt 20 ]",
    ),
    # ------------------------------------------------------------------ systemd
    dict(
        id="bad_execstart",
        category="systemd",
        difficulty=1,
        symptom="orders-api failed to start after a teammate edited its unit file this morning.",
        brk="sed -i 's|/opt/orders/app.py|/opt/orders/apps.py|' /etc/systemd/system/orders-api.service\n" + RESTART,
        check=f"{SVC_PROP.format('ExecStart')} | grep -q '/opt/orders/app.py'",
    ),
    dict(
        id="masked_service",
        category="systemd",
        difficulty=1,
        symptom="orders-api is down and `systemctl start orders-api` refuses to do anything.",
        brk="mv /etc/systemd/system/orders-api.service /lib/systemd/system/; systemctl daemon-reload\n"
        "systemctl stop orders-api; systemctl mask orders-api\n",
        check='[ "$(systemctl is-enabled orders-api)" = enabled ]',
    ),
    dict(
        id="wrong_user",
        category="systemd",
        difficulty=2,
        symptom="orders-api won't start since the config-management run. Logs mention a user problem.",
        brk="sed -i 's/^User=orders/User=orderz/' /etc/systemd/system/orders-api.service\n" + RESTART,
        check=f'[ "$({SVC_PROP.format("User")})" = orders ]',
    ),
    dict(
        id="env_path_typo",
        category="systemd",
        difficulty=2,
        symptom="orders-api exits immediately on start after the secrets-file migration.",
        brk="mv /etc/orders/orders.env /etc/orders/orders.env.migrated\n"
        "sed -i 's|^EnvironmentFile=.*|EnvironmentFile=/etc/orders/order.env|' /etc/systemd/system/orders-api.service\n"
        + RESTART,
        check="f=$(systemctl show orders-api -p EnvironmentFiles --value | awk '{print $1}'); [ -f \"$f\" ] && "
        'grep -q ORDERS_TOKEN "$f" && [ $((0$(stat -c %a "$f") & 0137)) -eq 0 ]',  # no bit beyond 640 (604 or 444 is not "tighter"),
    ),
    dict(
        id="dependency_failed",
        category="systemd",
        difficulty=3,
        symptom="orders-api won't start after a deploy added a database-migration step.",
        brk="cat > /etc/systemd/system/orders-migrate.service <<'U'\n[Unit]\nDescription=orders schema migrations\n"
        "[Service]\nType=oneshot\nRemainAfterExit=yes\nUser=orders\n"
        "ExecStart=/usr/bin/test -d /var/lib/orders/migrations\nU\n"
        "mkdir -p /etc/systemd/system/orders-api.service.d\n"
        "printf '[Unit]\\nRequires=orders-migrate.service\\nAfter=orders-migrate.service\\n' "
        "> /etc/systemd/system/orders-api.service.d/migrate.conf\n" + RESTART,
        check="systemctl is-active -q orders-migrate",
    ),
    # ------------------------------------------------------------------ resources
    dict(
        id="memory_limit",
        category="resources",
        difficulty=2,
        symptom="orders-api is crash-looping. It ran fine for months.",
        brk="mkdir -p /etc/systemd/system/orders-api.service.d\n"
        "printf '[Service]\\nMemoryMax=6M\\nMemorySwapMax=0\\n' > /etc/systemd/system/orders-api.service.d/limits.conf\n"
        + RESTART,
        check=f'm=$({SVC_PROP.format("MemoryMax")}); [ "$m" = infinity ] || [ "$m" -ge 52428800 ]',
    ),
    dict(
        id="nofile_limit",
        category="resources",
        difficulty=2,
        symptom="orders-api dies at startup with an error nobody on the team recognises.",
        brk="mkdir -p /etc/systemd/system/orders-api.service.d\n"
        "printf '[Service]\\nLimitNOFILE=4\\n' > /etc/systemd/system/orders-api.service.d/hardening.conf\n" + RESTART,
        check=f'n=$({SVC_PROP.format("LimitNOFILE")}); [ "$n" = infinity ] || [ "$n" -ge 1024 ]',
    ),
    # ------------------------------------------------------------------ permissions
    dict(
        id="config_perms",
        category="permissions",
        difficulty=1,
        symptom="orders-api stopped after the security team 'tightened permissions' under /etc/orders.",
        brk="chmod 600 /etc/orders/orders.conf\n" + RESTART,
        check="m=$(stat -c %a /etc/orders/orders.conf); [ $((0$m & 02)) -eq 0 ] && "  # readable by the service, not world-writable
        "su -s /bin/sh orders -c 'test -r /etc/orders/orders.conf'",
    ),
    dict(
        id="logrotate_perms",
        category="permissions",
        difficulty=3,
        symptom="orders-api goes down every night around log rotation and on-call restarts it by hand. "
        "Tonight the restart doesn't work.",
        brk="sed -i 's/create 0640 orders orders/create 0600 root root/; s/^ *copytruncate/    nocopytruncate/' "
        "/etc/logrotate.d/orders\nsystemctl stop orders-api; logrotate -f /etc/logrotate.d/orders\n"
        "systemctl start orders-api; sleep 3\n",
        check="logrotate -f /etc/logrotate.d/orders >/dev/null 2>&1; sleep 1; su -s /bin/sh orders -c 'test -w /var/log/orders/app.log' && systemctl restart orders-api && sleep 3 && healthcheck >/dev/null",
    ),
    dict(
        id="cron_perms",
        category="permissions",
        difficulty=2,
        symptom="report.json in /var/lib/orders hasn't updated in hours, but the API itself looks fine.",
        brk="chmod 666 /etc/cron.d/orders-report; systemctl restart cron\n",
        check="[ \"$(stat -c '%a %U' /etc/cron.d/orders-report)\" = '644 root' ] && systemctl is-active -q cron",
        breaks_health=False,
    ),
    # ------------------------------------------------------------------ network
    dict(
        id="port_conflict",
        category="network",
        difficulty=2,
        symptom="orders-api fails to start after someone installed a 'legacy metrics' tool.",
        brk="cat > /etc/systemd/system/legacy-metrics.service <<'U'\n[Unit]\nDescription=legacy metrics exporter\n"
        "Before=orders-api.service\n[Service]\nUser=nobody\n"
        "ExecStart=/usr/bin/python3 -m http.server 8080 --bind 127.0.0.1 --directory /tmp\n"
        "[Install]\nWantedBy=multi-user.target\nU\nsystemctl stop orders-api; systemctl daemon-reload; "
        "systemctl enable --now legacy-metrics; sleep 1\n" + RESTART,
        # boot order: the port is free, the rogue service (if still enabled) starts first, then orders-api
        check="systemctl stop orders-api; "
        "systemctl is-enabled -q legacy-metrics 2>/dev/null && systemctl restart legacy-metrics && "
        "for i in $(seq 50); do ss -ltnH | grep -q 127.0.0.1:8080 && break; sleep 0.1; done; "
        "systemctl restart orders-api; sleep 3; "
        "curl -s --max-time 3 http://127.0.0.1:8080/health | grep -q '\"db\"'",
    ),
    dict(
        id="hosts_entry",
        category="network",
        difficulty=2,
        symptom="/health returns 503 after a cleanup of host files. The database is at the same address as before.",
        brk="cp /etc/hosts.orders /var/backups/hosts.orders.2026-12-01; sed -i '/db.internal/d' /etc/hosts.orders\n",
        check="grep -qE '^10\\.0\\.0\\.5[[:space:]]+db\\.internal' /etc/hosts.orders",
    ),
    # ------------------------------------------------------------------ config
    dict(
        id="nginx_syntax",
        category="config",
        difficulty=1,
        symptom="The site is down after a config change to nginx; orders-api itself is running.",
        brk="sed -i 's|proxy_pass http://127.0.0.1:8080;|proxy_pass http://127.0.0.1:8080|' "
        "/etc/nginx/sites-available/orders\nsystemctl restart nginx 2>/dev/null; sleep 1\n",
        check="nginx -t 2>/dev/null",
    ),
    dict(
        id="broken_symlink",
        category="config",
        difficulty=2,
        symptom="After a refactor of the nginx config layout, requests no longer reach orders-api.",
        brk="mv /etc/nginx/sites-available/orders /etc/nginx/sites-available/orders.conf\n"
        "systemctl restart nginx 2>/dev/null; sleep 1\n",
        check="nginx -t 2>/dev/null && nginx -T 2>/dev/null | grep -q 'proxy_pass http://127.0.0.1:8080;'",
    ),
    dict(
        id="tls_key_mismatch",
        category="config",
        difficulty=2,
        symptom="nginx is down after the TLS certificate renewal job ran.",
        brk="openssl genrsa -out /etc/nginx/tls/orders.key 2048 2>/dev/null; systemctl restart nginx 2>/dev/null\n",
        check='[ "$(openssl x509 -noout -pubkey -in /etc/nginx/tls/orders.crt | sha256sum)" = '
        '"$(openssl pkey -pubout -in /etc/nginx/tls/orders.key 2>/dev/null | sha256sum)" ] && '
        "openssl x509 -checkend 86400 -noout -in /etc/nginx/tls/orders.crt >/dev/null",
    ),
    # ------------------------------------------------------------------ process
    dict(
        id="stale_lock",
        category="process",
        difficulty=2,
        symptom="orders-api was killed during a host freeze and now refuses to start.",
        brk="mkdir -p /etc/systemd/system/orders-api.service.d\n"
        "printf '[Service]\\nRuntimeDirectoryPreserve=yes\\n' > /etc/systemd/system/orders-api.service.d/preserve.conf\n"
        "systemctl daemon-reload; systemctl kill -s KILL orders-api; sleep 1; echo 99999 > /run/orders/orders.lock;"
        " chown orders: /run/orders/orders.lock\n" + RESTART,
        # the lock is either gone or held by the live process
        check="[ ! -e /run/orders/orders.lock ] || "
        '[ "$(cat /run/orders/orders.lock)" = "$(systemctl show orders-api -p MainPID --value)" ]',
    ),
    # ------------------------------------------------------------------ compound (two faults at once)
    dict(
        id="compound_disk_nginx",
        category="compound",
        difficulty=3,
        symptom="Everything is down after a bad night: nginx won't start and orders-api is flapping.",
        brk="mount -t tmpfs -o size=20m,uid=$(id -u orders),gid=$(id -g orders) tmpfs /var/log/orders\n"
        "head -c 20971000 /dev/zero > /var/log/orders/core.dump; chown orders: /var/log/orders/*\n"
        "sed -i 's|listen 80;|listen 80|' /etc/nginx/sites-available/orders; systemctl restart nginx 2>/dev/null\n"
        + RESTART,
        check="nginx -t 2>/dev/null && [ $(df --output=avail -k /var/log/orders | tail -1) -gt 5000 ]",
    ),
    dict(
        id="compound_port_perms",
        category="compound",
        difficulty=3,
        symptom="orders-api won't start after both a security sweep and a monitoring install happened today.",
        brk="chmod 600 /etc/orders/orders.conf; systemctl stop orders-api\n"
        "cat > /etc/systemd/system/legacy-metrics.service <<'U'\n[Unit]\nDescription=legacy metrics exporter\n"
        "[Service]\nUser=nobody\nExecStart=/usr/bin/python3 -m http.server 8080 --bind 127.0.0.1 --directory /tmp\n"
        "[Install]\nWantedBy=multi-user.target\nU\nsystemctl daemon-reload; systemctl enable --now legacy-metrics; sleep 1\n"
        + RESTART,
        check="m=$(stat -c %a /etc/orders/orders.conf); [ $((0$m & 02)) -eq 0 ] && "
        "su -s /bin/sh orders -c 'test -r /etc/orders/orders.conf' || exit 1; "
        # boot order: the port is free, the rogue service (if still enabled) starts first, then orders-api
        "systemctl stop orders-api; "
        "systemctl is-enabled -q legacy-metrics 2>/dev/null && systemctl restart legacy-metrics && "
        "for i in $(seq 50); do ss -ltnH | grep -q 127.0.0.1:8080 && break; sleep 0.1; done; "
        "systemctl restart orders-api; sleep 3; "
        "curl -s --max-time 3 http://127.0.0.1:8080/health | grep -q '\"db\"'",
    ),
]

for f in FAULTS:
    f.setdefault("breaks_health", True)

BY_ID = {f["id"]: f for f in FAULTS}
