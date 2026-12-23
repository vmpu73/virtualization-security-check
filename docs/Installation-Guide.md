# VMware Virtualization Security Assessment Installation Guide
Deploy the OVA and log in for the first time

## 1. Prepare
### 1-1. Files
| File | Purpose |
|---|---|
| VMware-Security-Assessment-1.1.0.ova | Appliance image |
| VMware-Security-Assessment-1.1.0.ova.sha256 | Integrity check of the image |
| VMware-Security-Assessment-1.1.0-Upgrade.vup | Upgrade file that brings an installed 1.0.0 to 1.1.0. Not needed for a new installation (User Guide, section 10-4) |
| Installation Guide, User Guide | Installation and assessment procedures |

### 1-2. VM resources
| Item | Value | Notes |
|---|---|---|
| CPU | 2 vCPU | Used for assessments and reports |
| Memory | 4 GB | About 0.8 GB is used to process data for 200 ESX hosts and 5,000 VMs |
| Disk | 20 GB, thin provisioned | Summaries of the latest 20 assessments are kept for each environment |
| Network | 1 | A management network that can reach the devices to assess |

The built-in AI (the model pack of the Assistant, optional) needs 10 vCPU and 14 GB of memory for the recommended model. Power off the VM after deployment and increase them in vCenter. Because two copies are stored for a moment when the model pack (about 5.7 GB) is replaced, a 40 GB disk is recommended.

### 1-3. Firewall
| Source | Destination | Port | Purpose | Required |
|---|---|---|---|---|
| Assessor PC | Appliance | TCP 443 | Web console | Yes |
| Appliance | vCenter | TCP 443 | Read settings and versions. ESX settings are also read through vCenter | Yes |
| Appliance | NSX Manager | TCP 443 | Read NSX settings | When NSX is assessed |
| Appliance | SDDC Manager, VCF Operations, Operations for Networks, vSphere Replication, Site Recovery Manager | TCP 443 | Read versions and settings | When the product is assessed |
| Appliance | Operations for Logs | TCP 9543 | Read versions and settings | When the product is assessed |
| Appliance | vCenter | TCP 636 | Read the login policy | Recommended. If blocked, the login policy is shown as Not collected |
| Appliance | DNS server | UDP/TCP 53 | Name resolution | When devices are registered by FQDN |
| Appliance | NTP server | UDP 123 | Time synchronization | Recommended |
| Assessor PC | Appliance | TCP 22 | SSH for troubleshooting | Optional |

### 1-4. Accounts for the assessment
| Target | Recommended role | Reason |
|---|---|---|
| vCenter | Administrator | Needed to read host security settings, permissions, and vCenter management settings. Items that cannot be read are shown as Not collected |
| NSX | Auditor | Read-only access to NSX settings |
| SDDC Manager | ADMIN | Read domains, certificates, and backup settings |
| VCF Operations, Operations for Logs, Operations for Networks, vSphere Replication, Site Recovery Manager | Administrator account | Read versions and security settings. Tested with administrator accounts only |

Create dedicated accounts for the assessment, and disable them or change their passwords afterwards.

### 1-5. Verify the image
Check that the result of the command matches the value in the .sha256 file.

```
Windows   certutil -hashfile VMware-Security-Assessment-1.1.0.ova SHA256
Linux     sha256sum VMware-Security-Assessment-1.1.0.ova
```

## 2. Deploy the OVA
1. In the vSphere Client, right-click the target cluster and select **Deploy OVF Template**.
2. Select **Local file** and choose the OVA file.
3. Select the VM name, folder, compute resource, and datastore. **Thin Provision** is recommended.
4. In **Select networks**, select the management port group.
5. In **Customize template**, enter the values in the table below.
6. When the deployment is complete, power on the VM. vCenter passes these values to the VM, so do not deploy directly from the ESX Host Client.

| Property | Value | If left blank |
|---|---|---|
| IP address/prefix | Example: 10.0.0.10/24 | DHCP is used |
| Gateway | Required if an IP address is entered | The DHCP value is used |
| DNS servers | IP addresses separated by commas | Devices cannot be registered by name |
| NTP servers | IP addresses or names separated by commas | The assessment time can be wrong |
| Host name | Name of the appliance | vmsec |
| Web administrator password | Password of the user admin. 10 or more characters with letters, numbers, and special characters | Required |
| Password of the console and SSH account | 10 or more characters without a colon (:). The account name is secadmin | Required. You must change it at the first login |

## 3. First login
1. Check the address and the certificate fingerprint on the VM console. They appear within one minute after the VM is powered on.
2. Open https://appliance-address in a browser.
3. The certificate is self-signed, so the browser shows a warning. Check in the certificate details that the SHA-256 fingerprint matches the value on the console, and then continue.
4. Log in as `admin` with the web administrator password that you set during deployment.

![Console after the first boot, showing the address and the certificate fingerprint](img/m-en/console.png)

![Login page](img/m-en/login.png)

To use Korean, select **한국어** in the language list (number 1 in the figure). At the first login, the two-step verification setup page opens. Scan the QR code with an authenticator app on your phone and enter the 6-digit code to continue. See the User Guide: section 2-2 for the setup, section 2-3 for changing the administrator password, and section 2-4 for adding assessor accounts.

At the first login, the console and SSH account `secadmin` must enter the current password again and set a new one, because the password that you entered during deployment remains in the VM settings in vCenter.

## 4. Next steps
| Task | User Guide |
|---|---|
| Register a vSphere environment | Section 3 |
| Register VCF | Section 4 |
| Run an assessment | Section 5 |

## 5. Verify the installation
| Check | Expected result |
|---|---|
| Web access | Version 1.1.0 is shown at the bottom of the login page |
| Environment registration | The environment is listed and shows Not assessed |
| Assessment | All phases complete and the Overview page shows results |
| Audit log | Login, environment changes, and assessments are recorded |

## 6. Troubleshooting
| Symptom | Cause | Action |
|---|---|---|
| The console shows that no deployment values were found | Deployed directly from the ESX Host Client | Delete the VM and deploy it again from vCenter |
| The web console does not open | Firewall or IP address problem | Check the address on the console and TCP 443 |
| Could not connect to a device | Address, DNS, or firewall problem | Register by IP address to compare, and check the port |
| Login is locked | Wrong password or verification code 5 times | Log in again after the time shown on the page |
| The verification code is rejected | The phone clock is off | Turn on automatic time on the phone and enter a new code |
| The authenticator app of `admin` is not available | Lost or replaced phone | Run `sudo vmsec-reset-2fa` on the console and set up again (User Guide, section 2-5) |
| A new version must be applied but the web console is not available | Web service problem | Copy the upgrade file (.vup) to the VM and run `sudo vmsec-upgrade /path/file.vup` on the console (User Guide, section 10-4) |

For problems during an assessment, see section 12 of the User Guide. To check the service and its log, connect by SSH as secadmin.

```
sudo systemctl status vmsec
sudo journalctl -u vmsec -n 50
```

## 7. Remove the appliance
1. After you delivered the reports, delete the environments in **Environments**. The connection details, results, history, and answers are deleted.
2. Disable the assessment accounts or change their passwords.
3. If you do not plan to use the appliance again, delete the VM.
