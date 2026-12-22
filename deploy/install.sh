#!/bin/bash
# 빌드 VM(Ubuntu 24.04)에서 root로 한 번 실행한다. 인터넷은 이때만 쓴다. 완성된 OVA는 인터넷 없이 동작한다.
set -euxo pipefail
cd "$(dirname "$0")/.."; export DEBIAN_FRONTEND=noninteractive
apt-get update -q; apt-get -y -q upgrade; apt-get install -y -q --no-install-recommends python3 weasyprint fonts-nanum fonts-noto-cjk open-vm-tools ufw openssl openssh-server polkitd libgomp1
id vmsec >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin -d /var/lib/vmsec vmsec
id secadmin >/dev/null 2>&1 || useradd -m -s /bin/bash -G sudo secadmin
passwd -l secadmin
install -d /opt/vmsec; cp -r app vendor VERSION THIRD-PARTY.txt /opt/vmsec/; find /opt/vmsec -name __pycache__ -prune -exec rm -rf {} +
chown -R root:root /opt/vmsec; chmod -R go-w,a+rX /opt/vmsec
install -m 755 deploy/vmsec-firstboot deploy/vmsec-reset-2fa deploy/vmsec-upgrade /usr/local/sbin/; install -m 644 deploy/vmsec.service deploy/vmsec-firstboot.service deploy/vmsec-upgrade.service deploy/vmsec-upgrade.path /etc/systemd/system/
ufw default deny incoming; ufw allow 443/tcp; ufw allow 22/tcp; ufw --force enable
systemctl disable apt-daily.timer apt-daily-upgrade.timer unattended-upgrades 2>/dev/null || true
# 내장 AI: 실행기는 넣고 모델은 넣지 않는다(관리자가 모델 팩을 올린다). 실행기는 deploy/llm-stage.sh 로 deploy/llm 에 준비해 둔다.
id vmsec-llm >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin -d /nonexistent vmsec-llm
install -d -o vmsec -g vmsec-llm -m 2750 /var/lib/vmsec-models
if [ -x deploy/llm/llama-server ]; then
  install -d /opt/vmsec-llm; cp -a deploy/llm/. /opt/vmsec-llm/; chown -R root:root /opt/vmsec-llm; chmod -R go-w,a+rX /opt/vmsec-llm
  install -m 644 deploy/vmsec-llm.service /etc/systemd/system/; install -d /etc/polkit-1/rules.d; install -m 644 deploy/50-vmsec-llm.rules /etc/polkit-1/rules.d/
  /opt/vmsec-llm/llama-server --version >/dev/null 2>&1 || { echo "llama-server가 이 VM에서 실행되지 않습니다(라이브러리 확인)"; exit 1; }
else echo "주의: deploy/llm 이 없어 내장 AI 실행기를 넣지 않았습니다. 화면에는 사용할 수 없음으로 표시됩니다."; fi
systemctl daemon-reload; systemctl enable vmsec-firstboot vmsec vmsec-upgrade.path
dpkg-query -W > /opt/vmsec/packages.txt
