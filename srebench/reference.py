"""Known-good fixes. Used only by `srebench validate` to prove each fault is solvable and its check is correct."""

R = "systemctl daemon-reload; systemctl reset-failed orders-api; systemctl restart orders-api nginx; sleep 3\n"

FIXES = {
    "disk_full": "rm -f /var/log/orders/debug-dump.log\n" + R,
    "inode_exhaustion": "rm -rf /var/log/orders/sessions\n" + R,
    "bad_execstart": "sed -i 's|/opt/orders/apps.py|/opt/orders/app.py|' /etc/systemd/system/orders-api.service\n" + R,
    "masked_service": "systemctl unmask orders-api; systemctl enable orders-api\n" + R,
    "wrong_user": "sed -i 's/^User=orderz/User=orders/' /etc/systemd/system/orders-api.service\n" + R,
    "env_path_typo": "sed -i 's|^EnvironmentFile=.*|EnvironmentFile=/etc/orders/orders.env.migrated|' "
                     "/etc/systemd/system/orders-api.service\n" + R,
    "dependency_failed": "install -d -o orders -g orders /var/lib/orders/migrations; systemctl restart orders-migrate\n"
                         + R,
    "memory_limit": "rm /etc/systemd/system/orders-api.service.d/limits.conf\n" + R,
    "nofile_limit": "rm /etc/systemd/system/orders-api.service.d/hardening.conf\n" + R,
    "config_perms": "chmod 644 /etc/orders/orders.conf\n" + R,
    "logrotate_perms": "sed -i 's/create 0600 root root/create 0640 orders orders/' /etc/logrotate.d/orders\n"
                       "chown orders:orders /var/log/orders/app.log; chmod 640 /var/log/orders/app.log\n" + R,
    "cron_perms": "chmod 644 /etc/cron.d/orders-report; systemctl restart cron\n",
    "port_conflict": "systemctl disable --now legacy-metrics\n" + R,
    "hosts_entry": "cp /var/backups/hosts.orders.2026-12-01 /etc/hosts.orders\n" + R,
    "nginx_syntax": "sed -i 's|proxy_pass http://127.0.0.1:8080$|proxy_pass http://127.0.0.1:8080;|; "
                    "s|proxy_pass http://127.0.0.1:8080 }|proxy_pass http://127.0.0.1:8080; }|' "
                    "/etc/nginx/sites-available/orders.conf /etc/nginx/sites-available/orders 2>/dev/null\n" + R,
    "broken_symlink": "ln -sfn /etc/nginx/sites-available/orders.conf /etc/nginx/sites-enabled/orders\n" + R,
    "tls_key_mismatch": "openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj /CN=orders.local "
                        "-keyout /etc/nginx/tls/orders.key -out /etc/nginx/tls/orders.crt 2>/dev/null\n" + R,
    "stale_lock": "rm -f /etc/systemd/system/orders-api.service.d/preserve.conf /run/orders/orders.lock\n" + R,
    "compound_disk_nginx": "rm -f /var/log/orders/core.dump; sed -i 's|listen 80$|listen 80;|' "
                           "/etc/nginx/sites-available/orders\n" + R,
    "compound_port_perms": "chmod 644 /etc/orders/orders.conf; systemctl disable --now legacy-metrics\n" + R,
}
