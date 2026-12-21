#!/bin/bash
# 내보내기 직전 빌드 VM에서 root로 실행한다. 빌드 계정, 키, 주소, 로그를 지우고 끈다. 이 뒤로는 로그인할 수 없다.
set -ux; rm -f /root/seal.sh
# 기록을 먼저 멈춘다. 나중에 멈추면 전원을 끄는 동안 빌드 VM의 이름과 주소가 로그에 다시 쌓인다. 저널은 메모리에만 쓰게 돌린다
hostname vmsec; journalctl --relinquish-var; systemctl stop syslog.socket rsyslog open-vm-tools vgauth || true
# 지울 파일의 내용을 먼저 0으로 덮는다. 지우기만 하면 디스크에 내용이 남는다
find /var/log /home/ubuntu /root /var/lib/cloud /var/lib/landscape /etc/netplan /etc/ssh/ssh_host_* /etc/hostname /etc/hosts /etc/machine-id \( -name '.bashrc' -o -name '.profile' \) -prune -o -type f -size +0 -exec shred -n0 -z {} +; sync
touch /etc/cloud/cloud-init.disabled; rm -f /etc/netplan/*.yaml /etc/ssh/sshd_config.d/* /etc/sudoers.d/90-* /etc/ssh/ssh_host_*
printf 'PermitRootLogin no\nPasswordAuthentication yes\nKbdInteractiveAuthentication no\nMaxAuthTries 3\nLoginGraceTime 30\nMaxStartups 10:30:60\n' > /etc/ssh/sshd_config.d/10-vmsec.conf
passwd -l root; passwd -l secadmin; rm -rf /root/.ssh /root/.cache /home/ubuntu /var/lib/cloud/* /var/lib/landscape/* /etc/vmsec /var/lib/vmsec-firstboot /var/lib/vmsec /var/cache/vmsec
sed -i -E '/^ubuntu:/d' /etc/passwd /etc/shadow /etc/group /etc/gshadow /etc/subuid /etc/subgid; sed -i -E 's/([:,])ubuntu(,|$)/\1\2/; s/,,/,/; s/:,/:/; s/,$//' /etc/group /etc/gshadow
apt-get clean; rm -rf /var/lib/apt/lists/*; echo vmsec > /etc/hostname; printf '127.0.0.1 localhost\n127.0.1.1 vmsec\n' > /etc/hosts
rm -rf /var/log/journal/* /var/log/vmware-*; find /var/log -type f -exec truncate -s0 {} +; rm -f /root/.bash_history /home/*/.bash_history
truncate -s0 /etc/machine-id; rm -f /var/lib/dbus/machine-id /var/lib/systemd/random-seed; rm -rf /tmp/* /var/tmp/*
# 지운 파일의 내용이 OVA에 남지 않게 빈 공간을 0으로 채운다
# ext4는 root도 쓰지 못하는 예약 공간(기본 16MB)을 남긴다. 그 자리에 지운 내용이 남으므로 예약을 0으로 바꾸고, 크기를 줄여 가며 세 번 채운다
echo 0 > /sys/fs/ext4/$(basename "$(findmnt -no SOURCE /)")/reserved_clusters; cat /sys/fs/ext4/*/reserved_clusters
dd if=/dev/zero of=/zero.1 bs=4M status=none; sync; sleep 6; dd if=/dev/zero of=/zero.2 bs=64k status=none; sync; sleep 6; dd if=/dev/zero of=/zero.3 bs=4k status=none; sync
df --output=avail / ; rm -f /zero.[123]; sync; fstrim -av; sync; systemctl poweroff
