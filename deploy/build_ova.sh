#!/bin/bash
# OVA를 만든다. 작업 PC에서 실행하고, 빌드 VM(Ubuntu 24.04 최소 설치)과 govc가 필요하다.
#   ./deploy/build_ova.sh prepare           설치 · 시험 후 PDF 보고서를 출력 폴더로 가져온다. 여러 번 실행할 수 있다.
#   ./deploy/build_ova.sh export            빌드 흔적을 지우고 VM을 끈 뒤 OVA를 만든다. 이 뒤로 빌드 VM에는 로그인할 수 없다.
# 환경 변수: BUILD_SSH(예: ubuntu@10.0.0.20, sudo 암호 없이 실행 가능해야 함), BUILD_VM(vCenter의 VM 이름), OUT(출력 폴더), GOVC_URL 등 govc 접속 정보
set -euo pipefail
cd "$(dirname "$0")/.."; VER=$(cat VERSION); NAME=VMware-Security-Assessment-$VER
die() { echo "중지: $*" >&2; exit 1; }
[ $# -eq 1 ] || die "prepare 또는 export를 지정하십시오."
: "${BUILD_SSH:?BUILD_SSH를 지정하십시오}" "${OUT:?OUT을 지정하십시오}"
mkdir -p "${OUT}"; OUT=$(cd "${OUT}" && pwd); vm() { local i; i=$(govc vm.info "${BUILD_VM}") && [[ $i == *"$1"* ]]; }; r() { ssh -o BatchMode=yes "$BUILD_SSH" "$@"; }
case $1 in
prepare)
  r 'grep -q "^VERSION_ID=\"24.04\"" /etc/os-release' || die "빌드 VM이 Ubuntu 24.04가 아니거나 접속할 수 없습니다."
  r 'sudo -n true' || die "빌드 VM에서 sudo를 암호 없이 실행할 수 없습니다."
  r 'rm -rf ~/vmsec-src && mkdir ~/vmsec-src'
  COPYFILE_DISABLE=1 tar --exclude __pycache__ -czf - app vendor deploy demo tests tools VERSION THIRD-PARTY.txt | r 'tar -xzf - -C ~/vmsec-src'
  r 'cd ~/vmsec-src && sudo ./deploy/install.sh'
  r 'cd ~/vmsec-src && python3 tests/smoke.py demo/demo.json && python3 tests/deploy_test.py && python3 tools/build_samples.py'
  r 'cat ~/vmsec-src/dist/sample/VMware-Security-Assessment-Sample-Report.pdf' > "${OUT}/appliance-report.pdf"
  echo "완료. ${OUT}/appliance-report.pdf의 글꼴과 표를 확인한 뒤 export를 실행하십시오." ;;
export)
  : "${BUILD_VM:?BUILD_VM을 지정하십시오}"; [ -s "${OUT}/appliance-report.pdf" ] || die "prepare를 먼저 실행하십시오."
  [ ! -e "${OUT}/$NAME.ova" ] && [ ! -e "${OUT}/export" ] || die "${OUT}에 이전 결과가 있습니다. 다른 폴더를 지정하십시오."
  [ "$(df -Pk "${OUT}" | awk 'NR==2{print int($4/1048576)}')" -ge "${MIN_GB:=12}" ] || die "${OUT}의 여유 공간이 ${MIN_GB}GB보다 적습니다."
  [ "$(govc vm.info "${BUILD_VM}" | grep -c '^Name:')" = 1 ] || die "vCenter에서 VM ${BUILD_VM} 1대를 찾지 못했습니다."
  ip=$(r 'hostname -I' | awk '{print $1}'); vm " $ip" || die "BUILD_SSH와 BUILD_VM이 서로 다른 VM입니다."
  [ -z "$(govc snapshot.tree -vm "${BUILD_VM}" 2>/dev/null)" ] || die "VM에 스냅샷이 있습니다. 스냅샷을 정리한 뒤 다시 실행하십시오."
  r 'sudo cp ~/vmsec-src/deploy/seal.sh /root/seal.sh && sudo systemd-run --collect --unit=vmsec-seal /bin/bash /root/seal.sh' || die "정리 작업을 시작하지 못했습니다."
  for _ in $(seq 180); do vm poweredOff && break; sleep 10; done
  vm poweredOff || die "30분 안에 VM이 꺼지지 않았습니다. 콘솔을 확인하십시오."
  govc export.ovf -vm "${BUILD_VM}" "${OUT}/export"
  python3 deploy/ovf_props.py "${OUT}/export" "${OUT}/$NAME.ova" "$VER"
  echo "완료. 새 VM으로 배포해 최초 접속, 점검, 보고서를 확인한 뒤 전달하십시오." ;;
*) die "prepare 또는 export를 지정하십시오." ;;
esac
