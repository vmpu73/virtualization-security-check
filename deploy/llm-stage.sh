#!/bin/bash
# 내장 AI 실행기 준비: llama.cpp 공식 릴리스의 Linux x64 CPU 빌드(llama-<릴리스>-bin-ubuntu-x64.tar.gz)에서 llama-server, 실행에 필요한
# 공유 라이브러리, LICENSE만 deploy/llm/ 에 꺼낸다. deploy/install.sh 가 이 폴더를 /opt/vmsec-llm 으로 넣는다. 모델은 넣지 않는다.
#   bash deploy/llm-stage.sh <llama-bXXXX-bin-ubuntu-x64.tar.gz> <릴리스 이름, 예: b12977> <SHA-256>
# SHA-256은 GitHub 릴리스 자산의 digest 값이다. 다르면 아무것도 꺼내지 않는다.
set -euo pipefail
cd "$(dirname "$0")/.."
[ $# -eq 3 ] || { echo "사용: bash deploy/llm-stage.sh <llama-bXXXX-bin-ubuntu-x64.tar.gz> <릴리스> <SHA-256>"; exit 2; }
TGZ=$1; REL=$2; SHA=$3
GOT=$( (sha256sum "$TGZ" 2>/dev/null || shasum -a 256 "$TGZ") | cut -d' ' -f1)
[ "$GOT" = "$SHA" ] || { echo "SHA-256이 다릅니다: 기대 $SHA, 실제 $GOT"; exit 1; }
[ ! -e deploy/llm ] || { echo "deploy/llm 이 이미 있습니다. 두 릴리스의 파일이 섞이지 않도록 먼저 다른 이름으로 옮기십시오."; exit 1; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
tar xzf "$TGZ" -C "$T"
S=$(dirname "$(find "$T" -name llama-server -type f | head -1)")
[ -x "$S/llama-server" ] || { echo "$TGZ 에 llama-server 가 없습니다."; exit 1; }
[ -f "$S/LICENSE" ] && grep -q 'Permission is hereby granted, free of charge' "$S/LICENSE" || { echo "LICENSE가 없거나 MIT 라이선스가 아닙니다."; exit 1; }
for p in libllama-server-impl.so 'libllama-common.so*' 'libmtmd.so*' 'libllama.so*' 'libggml.so*' 'libggml-base.so*' 'libggml-cpu-*.so'; do
  compgen -G "$S/$p" >/dev/null || { echo "$TGZ 에 $p 가 없습니다."; exit 1; }; done
N=deploy/llm; install -d "$N"
cp -a "$S/llama-server" "$S/LICENSE" "$N/"
cp -a "$S"/libllama-server-impl.so "$S"/libllama-common.so* "$S"/libmtmd.so* "$S"/libllama.so* "$S"/libggml.so* "$S"/libggml-base.so* "$S"/libggml-cpu-*.so "$N/"
echo "llama.cpp $REL" > "$N/VERSION"
echo "준비 완료: deploy/llm 에 $(ls deploy/llm | wc -l | tr -d ' ')개 파일 ($REL, $(du -sk deploy/llm | cut -f1) KB)"
