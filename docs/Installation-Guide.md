# VMware Virtualization Security Assessment Installation Guide
Deploy the OVA and log in for the first time

## 1. Prepare
### 1-1. Files
| File | Purpose |
|---|---|
| VMware-Security-Assessment-1.2.0.ova | Appliance image |
| VMware-Security-Assessment-1.2.0.ova.sha256 | Integrity check of the image |
| VMware-Security-Assessment-1.2.0-Upgrade.vup | Upgrade file that brings an installed 1.0.0 or 1.1.0 to 1.2.0. Not needed for a new installation (User Guide, section 10-4) |
| Installation Guide, User Guide | Installation and assessment procedures |

### 1-2. VM resources
| Item | Value | Notes |
|---|---|---|
| CPU | 2 vCPU | Used for assessments and reports |
| Memory | 4 GB | About 0.8 GB is used to process data for 200 ESX hosts and 5,000 VMs |
| Disk | 40 GB, thin provisioned | Summaries of the latest 20 assessments are kept for each environment |
| Network | 1 | A management network that can reach the devices to assess |

The built-in AI (the model pack of the Assistant, optional) needs 10 vCPU and 14 GB of memory for the recommended model. Power off the VM after deployment and increase them in vCenter. The disk of the OVA is 40 GB, so it does not need to be extended even though two copies are stored for a moment when the model pack (about 5.7 GB) is replaced.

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
Windows   certutil -hashfile VMware-Security-Assessment-1.2.0.ova SHA256
Linux     sha256sum VMware-Security-Assessment-1.2.0.ova
```

## 2. Deploy the OVA
Deploy the appliance with the Deploy OVF Template wizard of the vSphere Client. The wizard has eight steps. vCenter passes the deployment values to the VM, so do not deploy directly from the ESX Host Client.

### 2-1. Start the wizard
1. In the vSphere Client, right-click the target cluster and select **Deploy OVF Template**.

![Deploy OVF Template in the cluster menu](img/m-en/ovf-menu.png)

### 2-2. Select an OVF template
1. Select **Local file**.
2. Click **UPLOAD FILES** and choose the OVA file.
3. Click **NEXT**.

![Selecting the OVA file](img/m-en/ovf-1.png)

### 2-3. Select a name and folder
1. Enter the VM name. The wizard does not continue if the folder already has a VM with the same name.
2. Select the data center or folder for the VM.
3. Click **NEXT**.

![VM name and folder](img/m-en/ovf-2.png)

### 2-4. Select a compute resource
1. Select the cluster or host that runs the VM.
2. Check that **Compatibility** shows Compatibility checks succeeded.
3. Click **NEXT**.

![Compute resource and compatibility check](img/m-en/ovf-3.png)

### 2-5. Review details
1. Check that Product is VMware Virtualization Security Assessment and that Version is the version you want to install. Publisher shows No certificate present. Use the SHA-256 value in section 1-5 to confirm that the file is unchanged.
2. Click **NEXT**.

![Product name and version](img/m-en/ovf-4.png)

### 2-6. Select storage
1. In **Select virtual disk format**, select **Thin Provision**. The disk is 40 GB, and with Thin Provision it uses only the space that is written.
2. Select a datastore.
3. Click **NEXT**.

![Disk format and datastore](img/m-en/ovf-5.png)

### 2-7. Select networks
1. In **Destination Network**, select the management port group. The appliance must reach the target devices from this network on the ports in section 1-3.
2. Click **NEXT**.

![Management port group](img/m-en/ovf-6.png)

### 2-8. Customize template
1. Under **Network**, enter the address, gateway, DNS, NTP, and host name. The table below shows the format of each value.

![Network values](img/m-en/ovf-7a.png)

2. Scroll down and, under **Passwords**, enter and confirm the web administrator password.
3. Enter and confirm the password of the console and SSH account.
4. Click **NEXT**.

![Passwords](img/m-en/ovf-7b.png)

| Property | Value | If left blank |
|---|---|---|
| IP address/prefix | Example: 10.0.0.10/24 | DHCP is used |
| Gateway | Required if an IP address is entered | The DHCP value is used |
| DNS servers | IP addresses separated by commas | Devices cannot be registered by name |
| NTP servers | IP addresses or names separated by commas | The assessment time can be wrong |
| Host name | Name of the appliance | vmsec |
| Web administrator password | Password of the user admin. 10 or more characters with letters, numbers, and special characters | Required |
| Password of the console and SSH account | 10 or more characters without a colon (:). The account name is secadmin | Required. You must change it at the first login |

### 2-9. Ready to complete
1. Review the values and click **FINISH**.
2. Wait until the Deploy OVF template task in Recent Tasks shows Completed.
3. Select the deployed VM and power it on.

![Review of the entered values](img/m-en/ovf-8.png)

## 3. First login
1. Check the address and the certificate fingerprint on the VM console. They appear within one minute after the VM is powered on.
2. Open https://appliance-address in a browser.
3. The certificate is self-signed, so the browser shows a warning. Check in the certificate details that the SHA-256 fingerprint matches the value on the console, and then continue.
4. Log in as `admin` with the web administrator password that you set during deployment.

![Console after the first boot, showing the address and the certificate fingerprint](img/m-en/console.png)

![Login page](img/m-en/login.png)

To use Korean, select **한국어** in the language list (number 1 in the figure).

### 3-1. Set up two-step verification
Every account logs in with a password and a 6-digit code from an authenticator app on a phone. The setup page appears at the first login, and no other page can be used until setup is complete.

1. Prepare an authenticator app on your phone (Google Authenticator, Microsoft Authenticator, or similar).
2. Scan the QR code with the app. If the app cannot scan, enter the key under the QR code manually. Type: time based, 6 digits, 30 seconds.
3. Enter the 6-digit code the app shows and click **Register**.

![Set up two-step verification](img/m-en/2fa-mfa-enroll.png)

Expected result: the Get started page or the Overview page appears. From the next login, the tool asks for the verification code after the password.

![Enter the verification code](img/m-en/2fa-login-code.png)

Cautions:
- If the code is rejected, check that the phone sets its time automatically. The appliance time must also be synchronized by NTP.
- A code can be used only once. Wait for the next code and enter it.
- When you change phones, open the account menu in the upper right corner, select **Register two-step verification again**, enter the current code, and register the new key.

See the User Guide: section 2-3 for changing the administrator password and section 2-4 for adding assessor accounts.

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
| Web access | Version 1.2.0 is shown at the bottom of the login page |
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
