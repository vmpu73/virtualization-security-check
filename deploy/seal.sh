#!/bin/bash
# 내보내기 직전 빌드 VM에서 root로 실행한다. 빌드 계정, 키, 주소, 로그를 지우고 끈다. 이 뒤로는 로그인할 수 없다.
set -ux; rm -f /root/seal.sh
# 기록을 먼저 멈춘다. 나중에 멈추면 전원을 끄는 동안 빌드 VM의 이름과 주소가 로그에 다시 쌓인다. 저널은 메모리에만 쓰게 돌린다
hostname vmsec; journalctl --relinquish-var; systemctl stop syslog.socket rsyslog open-vm-tools vgauth || true
touch /etc/cloud/cloud-init.disabled; rm -f /etc/netplan/*.yaml /etc/ssh/sshd_config.d/* /etc/sudoers.d/90-* /etc/ssh/ssh_host_*
printf 'PermitRootLogin no\nPasswordAuthentication yes\nKbdInteractiveAuthentication no\nMaxAuthTries 3\nLoginGraceTime 30\nMaxStartups 10:30:60\n' > /etc/ssh/sshd_config.d/10-vmsec.conf
passwd -l root; passwd -l secadmin; rm -rf /root/.ssh /root/.cache /home/ubuntu /var/lib/cloud/* /etc/vmsec /var/lib/vmsec-firstboot /var/lib/vmsec /var/cache/vmsec
sed -i -E '/^ubuntu:/d' /etc/passwd /etc/shadow /etc/group /etc/gshadow /etc/subuid /etc/subgid; sed -i -E 's/([:,])ubuntu(,|$)/\1\2/; s/,,/,/; s/:,/:/; s/,$//' /etc/group /etc/gshadow
apt-get clean; rm -rf /var/lib/apt/lists/*; echo vmsec > /etc/hostname; printf '127.0.0.1 localhost\n127.0.1.1 vmsec\n' > /etc/hosts
rm -rf /var/log/journal/* /var/log/vmware-*; find /var/log -type f -exec truncate -s0 {} +; rm -f /root/.bash_history /home/*/.bash_history
truncate -s0 /etc/machine-id; rm -f /var/lib/dbus/machine-id /var/lib/systemd/random-seed; rm -rf /tmp/* /var/tmp/*
# 지운 파일의 내용이 OVA에 남지 않게 빈 공간을 0으로 채운다
dd if=/dev/zero of=/zero.fill bs=4M status=none; sync; rm -f /zero.fill; fstrim -av; sync; systemctl poweroff
