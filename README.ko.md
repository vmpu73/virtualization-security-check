# VMware 가상화 보안점검

[English](README.md)

vSphere, NSX, VCF, 관리 제품의 보안 취약점과 설정을 읽기 전용으로 점검하고, 조치할 순서를 PDF 보고서와 Excel로 정리하는 어플라이언스입니다.

![종합 현황](docs/img/ui-home.png)

> 고지: 이 도구는 Broadcom 기술 지원 엔지니어가 현장 보안점검을 돕기 위해 제공합니다. Broadcom 정식 제품이 아니며, 표준 지원 프로그램의 지원 대상이 아닙니다. 어떠한 보증도 없이 있는 그대로(AS IS) 제공됩니다.

## 주요 기능
- 보안 취약점(Broadcom 보안 권고)과 보안 설정 판정, 공격 시나리오, 조치 계획
- 보안 점수: 100점 기준 점수와 등급, 보안 영역 7개의 준수율, 금융위원회 혁신방안의 점검 구분 5개 대응, 조치 단계별 예상 점수
- 보안 강화 제안: VMware 보안 기능 51개의 현재 사용 상태, 권장 구성 6개, 도입 순서, 도입 검토 절차와 검증(PoC) 계획
- 2단계 인증: 모든 계정이 암호와 인증 앱의 6자리 코드로 로그인. 기본 계정은 `admin`이며 점검 담당자 계정을 추가할 수 있음
- PDF 보고서와 조치 목록 Excel(영문, 한국어). 보고서 스타일 5가지
- 점검 기준 갱신: 서명된 갱신 파일(.vsb)을 올려 보안 권고와 실제 악용 목록을 최신으로 교체. 인터넷 연결 불필요
- 제품 업그레이드: 서명된 업그레이드 파일(.vup)을 화면에서 적용. 데이터 유지, 실패하면 이전 버전으로 자동 복구
- Assistant: 보안 권고와 점검 결과를 질문으로 조회. 답은 어플라이언스 안의 자료만 사용. 모델 팩을 올리면 어플라이언스 안의 AI 모델이 답을 문장으로 정리(Preview)
- Avi Load Balancer Controller 직접 점검

## 상태
버전 1.2.0입니다. 공격 시나리오 9가지의 시뮬레이션, 제품별 제안, 양자내성암호 전환 준비 현황, vSphere Supervisor(VKS)와 Avi 가상 서비스 점검이 추가되었고, 조치 방법을 공식 문서와 다시 대조해 바로잡았습니다. 새로 설치할 때는 OVA를, 이미 설치한 1.0.0 또는 1.1.0을 올릴 때는 업그레이드 파일(.vup)을 [Releases](../../releases)에서 다운로드합니다. 두 파일 모두 .sha256 파일로 무결성을 확인합니다.

## 문서
| 문서 | 내용 |
|---|---|
| [소개서](docs/소개서.md) | 확인할 수 있는 항목, 구조, 제한 사항 |
| [설치 · 구성 가이드](docs/설치구성가이드.md), [Installation Guide](docs/Installation-Guide.md) | 사전 준비, OVA 배포, 최초 접속 |
| [사용 설명서](docs/운영활용가이드.md), [User Guide](docs/User-Guide.md) | 환경과 VCF 등록, 점검 실행, 결과 확인, 보고서, 재점검을 화면과 함께 설명 |
| [점검 기준서](docs/점검기준서.md) | 점검하는 취약점과 설정의 전체 목록, 근거, 판정 방법, 한계 |
| [변경 이력](CHANGELOG.md) | 버전별 변경 내용 |
| [릴리스 절차](RELEASING.md) | 기준 갱신, 시험, 문서와 OVA 생성 |

## 점검 기준
| 기준 | 수 |
|---|---|
| Broadcom 보안 권고(VMSA), 2020년 이후 | 141건 |
| VCF Security Configuration Guide 9.1. vSphere 9.x, NSX, vSAN, 관리 제품 | 260개 |
| vSphere Security Configuration Guide 8. vSphere 8.x | 156개 |
| KISA 주요정보통신기반시설 상세가이드 2026판, 가상화 장비 | 25개 |
| 자체 점검(침해 흔적, 백업, 분산 방화벽, VCF, Avi Load Balancer) | 20개 |

## 예시 화면 실행
장비 없이 예시 데이터로 화면을 확인합니다. Python 3.12 이상이 필요하며 추가 패키지는 없습니다. PDF 보고서를 만들 때만 WeasyPrint 또는 Chrome이 필요합니다.

```
python tests/demo_server.py 8910
```

브라우저에서 http://127.0.0.1:8910 을 열고 아이디 `admin`, 암호 `Demo-only-2026!`로 로그인합니다. 이 암호는 예시 화면에서만 사용합니다. 화면은 영문으로 시작하며 로그인 화면의 언어 목록에서 한국어로 바꿉니다.

## 구조
| 경로 | 내용 |
|---|---|
| `app/server.py` | 웹 서버, 로그인, 점검 실행 |
| `app/collect.py`, `rest.py`, `extra.py`, `esxcli.py` | 읽기 전용 수집 |
| `app/rules.py`, `scg8.py`, `more.py`, `advisories.py`, `kisa.py` | 판정 |
| `app/report.py` | PDF와 Excel |
| `app/i18n.py`, `app/data/en.json` | 영문 화면과 보고서 |
| `app/data/` | 점검 기준 원본 |
| `vendor/` | 수정하지 않은 오픈소스 모듈([라이선스](THIRD-PARTY.txt)) |
| `deploy/` | OVA 제작 |
| `demo/` | 이름과 주소를 바꾼 예시 데이터 |
