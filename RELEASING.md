# 릴리스 절차

## 1. 점검 기준 갱신
1. `app/data/vmsa.json`(Broadcom 보안 권고), `app/data/kev.json`(CISA 악용 목록), `app/data/controls.csv`(VCF Security Configuration Guide)를 새 판으로 교체합니다.
2. 새 권고의 한국어 설명을 `app/data/titles.json`에 추가합니다.
3. `VERSION`과 `CHANGELOG.md`를 수정합니다.

## 2. 시험
```
python tests/smoke.py demo/demo.json     # 로그인, 접근 차단, 답변, 보고서
python tests/pin.py                      # 인증서 지문이 다르면 암호를 보내지 않는지
python tests/deploy_test.py              # 배포 값 처리와 OVF 변환
python tests/demo_server.py 8910         # 예시 화면
python tests/shots.py 출력폴더 light     # 전체 화면 캡처와 오류 검사
```

## 3. 문서
```
python tools/figs.py
python tools/build_basis.py              # 점검 기준서의 표를 기준 데이터에서 생성
python tools/build_docs.py               # dist/docs/에 PDF와 Word 생성
```

## 4. OVA
1. Ubuntu 24.04 VM에 저장소를 복사하고 root로 `deploy/install.sh`를 실행합니다.
2. 웹 화면과 PDF 보고서를 확인합니다.
3. `deploy/seal.sh`를 실행합니다. 빌드 계정과 로그를 지우고 VM을 종료합니다.
4. OVF로 내보낸 뒤 `python deploy/ovf_props.py <폴더> <결과.ova> <버전>`을 실행합니다.
5. 새 VM으로 배포해 최초 접속, 점검, 보고서까지 확인합니다.
6. OVA와 .sha256, `dist/docs/`의 문서를 릴리스에 첨부합니다.

공개하기 전에 저장소 전체와 커밋 이력에 장비 주소, 암호, 고객 이름이 없는지 확인합니다.
