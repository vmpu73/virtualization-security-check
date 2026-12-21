# 릴리스 절차

## 1. 점검 기준 갱신
1. `app/data/vmsa.json`(Broadcom 보안 권고), `app/data/kev.json`(CISA 악용 목록), `app/data/controls.csv`(VCF Security Configuration Guide), `app/data/scg8.json`(vSphere Security Configuration Guide 8)을 새 판으로 교체합니다.
2. 새 권고의 한국어 설명을 `app/data/titles.json`에 추가합니다.
3. 화면과 결과에 새로 넣은 한국어 문장의 영문을 `app/data/en.json`에 추가합니다. 빠진 문장은 `tests/lang.py`가 찾습니다.
4. `VERSION`과 `CHANGELOG.md`를 수정합니다.

## 2. 시험
```
python tests/smoke.py demo/demo.json     # 로그인, 접근 차단, 답변, 보고서
python tests/lang.py demo/demo.json      # 영문 화면과 보고서에 한국어가 남지 않는지
python tests/words.py demo/demo.json     # 보고서 표에서 낱말이 끊기지 않는지
python tests/pin.py                      # 인증서 지문이 다르면 암호를 보내지 않는지
python tests/deploy_test.py              # 배포 값 처리와 OVF 변환
python tests/demo_server.py 8910         # 예시 화면
python tests/shots.py 출력폴더 light 1440 ko   # 전체 화면 캡처와 오류 검사
python tests/manual_shots.py ko en       # 설명서 그림(docs/img/m-ko, m-en)
```

## 3. 문서
```
python tools/figs.py
python tools/build_basis.py              # 점검 기준서의 표를 기준 데이터에서 생성
python tools/build_docs.py               # dist/docs/에 PDF와 Word 생성
python tools/build_samples.py            # dist/sample/에 예시 보고서와 조치 목록 생성
```

## 4. OVA
1. Ubuntu 24.04를 최소 설치한 빌드 VM을 준비합니다. SSH 키로 접속하고 sudo를 암호 없이 실행할 수 있어야 합니다. 스냅샷은 두지 않습니다.
2. `BUILD_SSH`, `OUT`을 지정하고 `./deploy/build_ova.sh prepare`를 실행합니다. 설치와 시험을 마치고 어플라이언스에서 만든 PDF 보고서를 출력 폴더로 가져옵니다.
3. 가져온 `appliance-report.pdf`의 글꼴과 표를 확인합니다.
4. `BUILD_VM`과 govc 접속 정보를 지정하고 `./deploy/build_ova.sh export`를 실행합니다. 빌드 계정과 로그를 지우고 VM을 종료한 뒤 OVA와 .sha256을 만듭니다. 이 뒤로 빌드 VM에는 로그인할 수 없습니다.
5. `python tools/scan_ova.py 파일.ova '빌드 VM 이름|빌드 VM 주소|계정|암호'`로 디스크 전체에 빌드 정보가 남지 않았는지 확인합니다. 지운 영역까지 검사합니다.
6. 새 VM으로 배포해 최초 접속, 점검, 보고서까지 확인합니다.
7. OVA와 .sha256, `dist/docs/`의 문서를 릴리스에 첨부합니다.

공개하기 전에 저장소 전체와 커밋 이력에 장비 주소, 암호, 고객 이름이 없는지 확인합니다.
