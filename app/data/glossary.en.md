## CVE (vulnerability identifier)
A unique identifier given to each publicly disclosed vulnerability, written CVE-year-number. Vendors and security agencies use it to refer to the same flaw by the same name. One security advisory can contain several CVEs.

## CVSS (vulnerability score, severity)
An international standard that rates how dangerous a vulnerability is on a scale from 0.0 to 10.0. Higher is worse. 9.0 and above is Critical, 7.0 to 8.9 is High, 4.0 to 6.9 is Medium, and 0.1 to 3.9 is Low. The score reflects whether network access alone is enough, whether an account is needed, and how large the impact is. This product shows the CVSS score written in the security advisory.

## VMSA (VMware Security Advisory)
The official advisory in which Broadcom announces a vulnerability in VMware products and the fixed versions. Each has a number in the form VMSA-year-sequence. This product compares the installed version with the fixed version in the advisory and reports Not applied, Applied, Needs review, or Not applicable.

## KEV (Known Exploited Vulnerabilities, CISA, ransomware)
The catalog in which the US agency CISA lists vulnerabilities confirmed to be used in real attacks. A vulnerability on this list is being exploited in practice, so it is patched first. The catalog also marks use in ransomware attacks, and this product shows both on screen and in the report.

## SCG (Security Configuration Guide, hardening)
The official list of recommended security settings published by Broadcom. It states, control by control, which setting should have which value to run the product more safely. Tightening settings this way to reduce the attack surface is called hardening. This product compares the values read from the environment with the recommended values in the guide.

## KISA criteria (Korean criteria, HV items)
The detailed guide of the Korea Internet and Security Agency (KISA) for technical vulnerability analysis of critical information infrastructure. This product assesses its virtualization items HV-01 to HV-25. The result is used for audits in Korea.

## Result types (difference between Met, Not met, Needs review, Customer check, Not applicable, Not collected)
- Not met: the value read differs from the recommended value, or the version is lower than the fixed version. Action is needed.
- Needs review: the value was read, but whether it is right depends on the purpose or an exception. The person in charge decides.
- Met: the value read equals the recommended value or is safer.
- Customer check: a procedure outside the devices, or something visible only on a screen, so the person in charge must answer. Answer it on the Customer check screen.
- Not applicable: a product or feature that is not used, or a setting that does not exist in this version.
- Not collected: the value could not be read in this assessment.

## Priority (P0, P1, P2)
The priority of the official guide is used as is. P0 controls are met first, P1 next, and P2 controls are decided by the environment.

## Assessment criteria (what this product compares against)
This product compares the versions and settings read from the environment with published criteria. There are six. First, Broadcom security advisories (VMSA) to find vulnerabilities that remain in the installed versions. Second, the CISA Known Exploited Vulnerabilities catalog to mark whether a vulnerability was used in real attacks and ransomware. Third, the VCF Security Configuration Guide for vSphere 9.x, NSX, vSAN, and management products. Fourth, the vSphere Security Configuration Guide 8 for vSphere 8.x. Fifth, the virtualization items of the KISA guide for Korean criteria. Sixth, built-in checks for items without an official value, such as signs of compromise, backup, and the distributed firewall. The Criteria screen shows the criteria and editions used, the recommended value and result of each control, the assessment method, and what was not assessed.

## HyperArmor (VMware HyperArmor, hypervisor defence)
An add-on hypervisor defence product for ESX hosts. It has three functions. Virtual Patching blocks exploitation of known vulnerabilities on the host before the patch is applied, without a reboot. Allowlisting controls which programs and scripts may run on the host with an allow list. SSH multi-factor login requires a one-time code in addition to the password, so an account password alone cannot open the host. It needs a separate licence and a management console, and applies to ESX 8.x and later. It does not replace regular patching and does not protect a vCenter that is already compromised. Start in a record-only mode to check the effect on operations. In this product it is shown with a purple border in recommended configuration A (hypervisor protection) of the hardening proposals. Whether it is deployed cannot be read from the devices, so it is asked as a customer check.

## Lockdown Mode
A setting that allows an ESX host to be managed only through vCenter. When it is on, direct login to the host is closed, which stops an attacker from entering with a stolen host account.

## Hardening proposals (recommended configurations)
A screen that proposes VMware security features that make attacks harder, separate from fixing the findings. It has six groups: hypervisor protection, management plane protection, lateral movement containment, public service protection, data protection and recovery, and detection and continuous assessment. For each feature it shows whether this environment uses it, can use it now, or needs preparation or a separate licence. It is not counted in the met and not met totals.
