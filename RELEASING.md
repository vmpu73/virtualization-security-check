# 릴리스 절차

## 1. 점검 기준 갱신
1. `app/data/vmsa.json`(Broadcom 보안 권고), `app/data/kev.json`(CISA 악용 목록), `app/data/controls.csv`(VCF Security Configuration Guide), `app/data/scg8.json`(vSphere Security Configuration Guide 8)을 새 판으로 교체합니다.
2. 새 권고의 한국어 설명을 `app/data/titles.json`에 추가합니다.
3. 화면과 결과에 새로 넣은 한국어 문장의 영문을 `app/data/en.json`에 추가합니다. 빠진 문장은 `tests/lang.py`가 찾습니다.
4. `VERSION`과 `CHANGELOG.md`를 수정합니다.
5. 이미 배포한 어플라이언스에 보안 권고와 악용 목록만 전달하려면 `python tools/build_baseline.py 서명키파일 출력폴더`로 점검 기준 갱신 파일(.vsb)을 만듭니다. 기준일(`vmsa.json`의 made)이 배포한 판보다 새로워야 받아들입니다. 세 번째 인자로 이전 판 .vsb를 주면 새로 추가된 권고, 내용이 바뀐 권고, 악용 목록에 새로 오른 취약점을 적은 변경 내용 문서(.md, 영문과 한글)를 함께 만듭니다. 매월 1회 만들어 .vsb, .md를 릴리스에 올리고, 받는 사람은 변경 내용 문서를 보고 갱신할지 판단합니다.
6. 새 버전을 업그레이드 파일로 전달하려면 `python tools/build_upgrade.py 서명키파일 출력폴더`로 .vup을 만듭니다. `VERSION`이 배포한 버전보다 높아야 받아들입니다.

서명 키는 저장소와 OVA에 넣지 않습니다. 제품에 들어 있는 것은 공개 키(`app/signed.py`의 PUB)뿐이며, 서명 키를 바꾸면 이전 버전의 어플라이언스는 새 파일을 받지 않습니다.

## 2. 시험
```
python tests/smoke.py demo/demo.json     # 로그인, 접근 차단, 답변, 보고서
python tests/lang.py demo/demo.json      # 영문 화면과 보고서에 한국어가 남지 않는지
python tests/words.py demo/demo.json     # 보고서 표에서 낱말이 끊기지 않는지
python tests/auth.py                     # 2단계 인증과 로컬 사용자
python tests/logic.py                    # 판정 로직
python tests/baseline.py                 # 점검 기준 갱신 파일의 서명, 거부, 되돌리기
python tests/upgrade.py                  # 업그레이드 파일 확인, 적용, 자동 복구
python tests/assist.py                   # Assistant 답변과 AI 모델 연결
python tests/model.py                    # 내장 AI: 모델 팩 올리기와 거부, 켜기와 끄기, 가짜 실행기로 답 받기
python tests/pin.py                      # 인증서 지문이 다르면 암호를 보내지 않는지
python tests/deploy_test.py              # 배포 값 처리와 OVF 변환
python tests/demo_server.py 8910         # 예시 화면
python tests/shots.py 출력폴더 light 1440 ko   # 전체 화면 캡처와 오류 검사
python tests/manual_shots.py ko en       # 설명서 그림(docs/img/m-ko, m-en)
python tests/manual_shots2.py ko en      # 설명서 그림(시스템, 보고서 스타일, Assistant, Avi 등록)
```

## 3. 문서
```
python tools/figs.py
python tools/build_basis.py              # 점검 기준서의 표를 기준 데이터에서 생성
python tools/build_guide.py              # Assistant가 읽는 설명 자료(app/data/guide.json). 설명서나 용어 풀이를 고치면 실행
python tools/build_docs.py               # dist/docs/에 PDF와 Word 생성
python tools/build_samples.py            # dist/sample/에 예시 보고서와 조치 목록 생성
```

## 4. OVA
1. Ubuntu 24.04를 최소 설치한 빌드 VM을 준비합니다. SSH 키로 접속하고 sudo를 암호 없이 실행할 수 있어야 합니다. 스냅샷은 두지 않습니다.
2. 내장 AI 실행기를 넣으려면 llama.cpp 공식 릴리스의 `llama-<릴리스>-bin-ubuntu-x64.tar.gz`를 받아 `bash deploy/llm-stage.sh 파일 릴리스 SHA-256`으로 `deploy/llm/`에 준비합니다. 모델은 넣지 않습니다. 준비하지 않으면 화면에 내장 AI가 사용할 수 없음으로 표시됩니다. 빌드 VM의 디스크는 40 GB로 만듭니다.
3. `BUILD_SSH`, `OUT`을 지정하고 `./deploy/build_ova.sh prepare`를 실행합니다. 설치와 시험을 마치고 어플라이언스에서 만든 PDF 보고서를 출력 폴더로 가져옵니다.
4. 가져온 `appliance-report.pdf`의 글꼴과 표를 확인합니다.
5. `BUILD_VM`과 govc 접속 정보를 지정하고 `./deploy/build_ova.sh export`를 실행합니다. 빌드 계정과 로그를 지우고 VM을 종료한 뒤 OVA와 .sha256을 만듭니다. 이 뒤로 빌드 VM에는 로그인할 수 없습니다.
6. `python tools/scan_ova.py 파일.ova '빌드 VM 이름|빌드 VM 주소|계정|암호'`로 디스크 전체에 빌드 정보가 남지 않았는지 확인합니다. 지운 영역까지 검사합니다.
7. 새 VM으로 배포해 최초 접속, 점검, 보고서까지 확인합니다. 시험용 .vsb와 .vup을 올려 점검 기준 갱신과 제품 업그레이드(재시작, 자동 복구)도 확인합니다. VM을 vCPU 10개, 메모리 14 GB로 늘린 뒤 모델 팩을 올려 내장 AI의 시작, 답변, 유휴 중지, 메모리 사용량(MemoryMax 10 GB 안)도 확인합니다.
8. OVA와 .sha256, `dist/docs/`의 문서를 릴리스에 첨부합니다.

공개하기 전에 저장소 전체와 커밋 이력에 장비 주소, 암호, 고객 이름이 없는지 확인합니다.
