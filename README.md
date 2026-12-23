# VMware Virtualization Security Assessment

[한국어](README.ko.md)

A read-only appliance that checks vSphere, NSX, VCF, and the management products for known vulnerabilities and insecure settings. It ranks the findings and produces a PDF report and an Excel action list, in English or Korean.

![Overview page](docs/img/m-en/home.png)

> Notice: This tool is provided by Broadcom technical support engineers for field security assessment. It is not a Broadcom product and is not supported under any Broadcom standard support program or service. It is provided AS IS without warranty of any kind.

## Get started
1. Download the OVA and the .sha256 file from the [Releases](../../releases) page, and compare the SHA-256 value.
2. Deploy the OVA from vCenter and enter the network settings and passwords. See the [Installation Guide](docs/Installation-Guide.md).
3. Register the environment and run an assessment. See the [User Guide](docs/User-Guide.md).

Every account logs in with a password and a 6-digit code from an authenticator app (two-step verification). Besides the findings, the results include a security enhancement proposal: the adoption state of 51 VMware security capabilities, six recommended configurations, and a roadmap.

Other functions: five report styles for the PDF cover and colors; a signed baseline update file (.vsb) that brings the advisories and the exploited-vulnerability list up to date without an internet connection; a signed upgrade file (.vup) that applies a new version while keeping the data and restores the previous version on failure; an Assistant that answers questions about advisories and results from the data on the appliance only, with an optional built-in AI model that runs on the appliance after a model pack is uploaded (Preview); and direct assessment of the Avi Load Balancer Controller.

Version 1.2.0 adds an animated simulation of nine attack scenarios calculated from the settings that were read (nothing is sent to the devices), proposals for five products with evidence from the environment and an adoption journey, a post-quantum cryptography readiness view, checks for vSphere Supervisor (VKS) and Avi virtual services, and remediation text that was rechecked against the official guides. For a new installation, download the OVA. To bring an installed 1.0.0 or 1.1.0 to 1.2.0, download the upgrade file (.vup) and apply it on the System page.

The appliance does not change any setting in the assessed environment. It needs no Internet connection, and the results stay on the appliance.

## What is assessed
| Baseline | Count |
|---|---|
| Broadcom security advisories (VMSA) since 2020 | 141 |
| VCF Security Configuration Guide 9.1, for vSphere 9.x, NSX, vSAN, and management products | 260 |
| vSphere Security Configuration Guide 8, for vSphere 8.x | 156 |
| KISA (Korea Internet & Security Agency) guide, 2026 edition, virtualization section | 25 |
| Own checks for signs of compromise, backup, distributed firewall, VCF, and Avi Load Balancer | 20 |

The baseline is selected by the vCenter version, so one appliance can assess a site that runs several versions. Items that cannot be read are reported as not collected and are never counted as passed.

## Documents
| Document | Content |
|---|---|
| [Installation Guide](docs/Installation-Guide.md) ([한국어](docs/설치구성가이드.md)) | Prerequisites, OVA deployment, first login |
| [User Guide](docs/User-Guide.md) ([한국어](docs/운영활용가이드.md)) | Registration, assessment, results, reports, and reassessment, step by step with screenshots |
| [Overview, Korean](docs/소개서.md) | Scope, architecture, limitations |
| [Assessment criteria, Korean](docs/점검기준서.md) | Full list of vulnerabilities and settings with sources and decision rules |
| [Change log, Korean](CHANGELOG.md), [Release process, Korean](RELEASING.md) | Version history and build steps |

## Try it without an environment
The demo server shows sample data with changed names and addresses. It needs Python 3.12 or later and no other packages. WeasyPrint or Chrome is needed only for the PDF report.

```
python tests/demo_server.py 8910
```

Open http://127.0.0.1:8910 and log in as `admin` with the password `Demo-only-2026!`, which works only in the demo.

## Third-party software
See [THIRD-PARTY.txt](THIRD-PARTY.txt) for the licenses of the bundled modules, fonts, and baseline data.
