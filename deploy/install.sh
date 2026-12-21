#!/bin/bash
# 빌드 VM(Ubuntu 24.04)에서 root로 한 번 실행한다. 인터넷은 이때만 쓴다. 완성된 OVA는 인터넷 없이 동작한다.
set -euxo pipefail
cd "$(dirname "$0")/.."; export DEBIAN_FRONTEND=noninteractive
apt-get update -q; apt-get -y -q upgrade; apt-get install -y -q --no-install-recommends python3 weasyprint fonts-nanum fonts-noto-cjk open-vm-tools ufw openssl openssh-server
id vmsec >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin -d /var/lib/vmsec vmsec
id secadmin >/dev/null 2>&1 || useradd -m -s /bin/bash -G sudo secadmin
passwd -l secadmin
install -d /opt/vmsec; cp -r app vendor VERSION THIRD-PARTY.txt /opt/vmsec/; find /opt/vmsec -name __pycache__ -prune -exec rm -rf {} +
chown -R root:root /opt/vmsec; chmod -R go-w,a+rX /opt/vmsec
install -m 755 deploy/vmsec-firstboot /usr/local/sbin/; install -m 644 deploy/vmsec.service deploy/vmsec-firstboot.service /etc/systemd/system/
ufw default deny incoming; ufw allow 443/tcp; ufw allow 22/tcp; ufw --force enable
systemctl disable apt-daily.timer apt-daily-upgrade.timer unattended-upgrades 2>/dev/null || true
systemctl daemon-reload; systemctl enable vmsec-firstboot vmsec
dpkg-query -W > /opt/vmsec/packages.txt
