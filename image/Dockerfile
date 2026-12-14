# A small "production" host: systemd as PID 1, nginx -> orders-api (python), cron, logrotate.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
      systemd systemd-sysv dbus nginx cron logrotate openssl curl ca-certificates procps iproute2 \
      psmisc lsof less vim-tiny python3 sudo util-linux >/dev/null \
 && rm -rf /var/lib/apt/lists/* \
 && find /etc/systemd/system /lib/systemd/system -name '*getty*' -delete \
 && rm -f /lib/systemd/system/multi-user.target.wants/{systemd-logind,e2scrub_reap}.service
RUN useradd --system --home /var/lib/orders --shell /usr/sbin/nologin orders
COPY app.py /opt/orders/app.py
COPY orders.conf /etc/orders/orders.conf
COPY orders.env /etc/orders/orders.env
COPY orders-api.service /etc/systemd/system/orders-api.service
COPY nginx-orders /etc/nginx/sites-available/orders
COPY orders-report /etc/cron.d/orders-report
COPY logrotate-orders /etc/logrotate.d/orders
COPY healthcheck.sh /usr/local/bin/healthcheck
RUN chmod 640 /etc/orders/orders.env && chown root:orders /etc/orders/orders.env \
 && chmod 644 /etc/orders/orders.conf /etc/cron.d/orders-report && chmod 755 /usr/local/bin/healthcheck \
 && install -d -o orders -g orders /var/log/orders /var/lib/orders \
 && echo "10.0.0.5 db.internal" >> /etc/hosts.orders \
 && rm -f /etc/nginx/sites-enabled/default && ln -s /etc/nginx/sites-available/orders /etc/nginx/sites-enabled/orders \
 && mkdir -p /etc/nginx/tls && openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj /CN=orders.local \
      -keyout /etc/nginx/tls/orders.key -out /etc/nginx/tls/orders.crt 2>/dev/null \
 && systemctl enable orders-api nginx cron >/dev/null 2>&1
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
