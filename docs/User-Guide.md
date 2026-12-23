# VMware Virtualization Security Assessment User Guide
From registration to assessment, reporting, and reassessment

## 1. Workflow
This guide follows the order of the work so that you can do each step while looking at the screen. The red numbers in the figures match the numbered steps in the text. Device names and addresses in the figures are examples.

| Order | Task | Menu | Owner |
|---|---|---|---|
| 1 | Log in and change the password | Login page, admin menu | Assessor |
| 2 | Register environments and verify certificate fingerprints | Environments | Assessor |
| 3 | Run the assessment | Run assessment at the top | Assessor |
| 4 | Review the results | Overview, Vulnerabilities, Security settings | Assessor |
| 5 | Answer the items that cannot be read | Customer check | With the customer |
| 6 | Deliver the report | Report, All environments | Assessor |
| 7 | Remediate | Remediation plan, Action list (Excel) | Customer |
| 8 | Reassess and compare | History | Assessor |

The product only reads device settings. The customer decides on the remediation and carries it out.

### 1-1. How to register each environment
You can register environments with different versions and products in one appliance. One environment represents one vCenter.

| Your environment | How to register | Official baseline applied |
|---|---|---|
| vSphere 8.x, NSX 4.x | Section 3, Register environment | vSphere 8.0 baseline plus controls added in 9.1. NSX uses the 9.1 baseline |
| VCF 5.x | Section 4, Register VCF | vSphere 8.0 baseline plus controls added in 9.1. NSX and SDDC Manager use the 9.1 baseline |
| VCF 9.x | Section 4, Register VCF | 9.1 baseline |
| VCF Operations (vROps), Operations for Logs (vRLI), Operations for Networks (vRNI), vSphere Replication, Site Recovery Manager | Add as management products to the environment | 9.1 baseline |

The product was tested with vCenter 8.0.3, NSX 4.2.3, VCF 9.1.1, and the management products above. VCF 5.x has not been tested on a live system yet.

### 1-2. Before you start
| Prepare | Details |
|---|---|
| Addresses | FQDN or IP address of vCenter, NSX Manager, SDDC Manager, and management products |
| Accounts | Administrator role for vCenter and management products, Auditor role for NSX. Create a dedicated account and disable it after the assessment |
| Certificate fingerprints | SHA-256 fingerprints provided by the device administrators |
| Firewall | TCP 443 from the appliance to each device. Operations for Logs uses TCP 9543, and the vCenter login policy uses TCP 636 |

## 2. Log in
### 2-1. Log in
Open https://appliance-address in a browser.

1. Select the display language. The default is English.
2. Enter the user name `admin`.
3. Enter the web administrator password that you set when you deployed the OVA.
4. Click **Login**.

![Login](img/m-en/login.png)

Expected result: the Get started page appears if no environment is registered, or the Overview page appears if results exist. After five failed attempts, you cannot log in for the time shown on the page.

### 2-2. Set up two-step verification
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

### 2-3. Change the administrator password
Change the password after the first login. The password entered at deployment can remain in the VM properties in vCenter.

1. Click **admin** in the upper right corner and select **Change password**.
2. Use **한국어로 보기** in the same menu to switch to Korean.

![Admin menu](img/m-en/menu.png)

In the Change password dialog:

1. Enter the current password and the new password. The new password needs 10 or more characters with letters, numbers, and special characters.
2. Click **Change**.

![Change password](img/m-en/pw.png)

Expected result: all sessions are logged out and the login page appears. Log in with the new password.

### 2-4. Add a local user
The only built-in account is the administrator `admin`. Add local users only when several people share the assessment work. An added user has the Assessor role: the user can register environments, run assessments, and create reports, but cannot manage users.

1. Log in as `admin` and select **Users** in the left menu.
2. Click **Add user**.
3. Enter an ID and an initial password, and click **Add**. An ID starts with a lowercase letter and has 3 to 32 characters.
4. Hand the ID and the initial password to the user.

![Add user](img/m-en/2fa-user-add.png)

Expected result: the new user appears in the list as "Password change pending" and "Not registered". At the first login the user changes the password and sets up two-step verification.

![Users](img/m-en/2fa-users-2.png)

Use the buttons in the user list as follows.

| Button | When to use | Result |
|---|---|---|
| Reset password | The user forgot the password | You set a new password, and the user changes it at the next login. |
| Reset two-step verification | The user lost or changed the phone | The registration is cleared, and the user registers again at the next login. |
| Disabled | Block the account for a while | The user cannot log in, and open sessions end. |
| Delete | The account is no longer needed | The account is deleted. Audit records are kept. |

### 2-5. If the administrator loses the phone
Reset two-step verification of the `admin` account from the appliance console.

1. Open the console of the appliance VM in vCenter and log in with the console account `secadmin`.
2. Run the following command.

```
sudo vmsec-reset-2fa
```

3. Log in from the browser with `admin` and the password, and set up two-step verification again.

Expected result: the console shows "Two-step verification was reset for admin." and the reset is written to the audit log.

## 3. Register an environment
Use this section for vSphere environments without SDDC Manager. For VCF, use section 4.

### 3-1. Start
1. For VCF, click **Register VCF**.
2. For other environments, click **Register environment**.

![Start registration](img/m-en/first.png)

To add more environments, use the same buttons in the upper right corner of the **Environments** page.

### 3-2. Enter addresses and accounts
1. Enter the environment name and the addresses and accounts of vCenter and NSX.
2. To assess management products as well, enter the product type, address, and account.
3. For more products, click **Add product**.
4. Click **Check certificate**.

![Register environment](img/m-en/env-1.png)

| Field | Value | If left blank |
|---|---|---|
| Environment name | A name for the console and reports. Example: Production | Cannot save |
| vCenter address | FQDN or IP address without https:// | Cannot save |
| vCenter account | In account@domain format. Example: administrator@vsphere.local | Cannot save |
| NSX address | The NSX Manager cluster VIP is recommended | NSX items are not assessed |
| NSX account | An account with the Auditor role | Required if an NSX address is entered |
| Management products | Product type, address, and account | Advisories are matched by the version recorded in vCenter at deployment, and settings are shown as Customer check |

You can register SDDC Manager, VCF Operations, Operations for Logs, Operations for Networks, vSphere Replication, Site Recovery Manager, and Avi Load Balancer as management products. For Avi Load Balancer, enter the Controller address (the cluster VIP is recommended) and an administrator account. The version is matched against advisories, and six items are evaluated: scheduled backup, remote logging, time servers, API basic authentication, encryption of the management interface, and account lockout.

![Add Avi Load Balancer as a management product](img/m-en/env-avi.png)

This page never asks for passwords. You enter them only when you run an assessment.

### 3-3. Verify the certificate fingerprints
1. Compare the SHA-256 fingerprint of each device with the value from the device administrator.
2. If all of them match, click **Confirm and save**. If any value differs, cancel and ask the device administrator.

![Verify certificate fingerprints](img/m-en/env-2.png)

This check prevents your password from being sent to a different device. If a fingerprint changes later, the assessment stops without sending the password. Use this command to read a fingerprint:

```
openssl s_client -connect vcenter.example.com:443 </dev/null 2>/dev/null | openssl x509 -noout -fingerprint -sha256
```

Expected result: the environment appears in the list and Last assessed shows **Not assessed**.

## 4. Register VCF
Enter one SDDC Manager. The product finds the vCenter and NSX of every domain and registers them as environments.

### 4-1. Enter SDDC Manager
1. Enter the VCF name and the SDDC Manager address and account. The VCF name groups the domains in the console. Use `admin@local` or a vCenter Single Sign-On administrator.
2. Click **Check certificate**.

![Enter SDDC Manager](img/m-en/vcf-1.png)

### 4-2. Verify the fingerprint and find domains
1. Compare the SDDC Manager fingerprint with the value from the device administrator.
2. If it matches, enter the SDDC Manager password. The password is used only to find domains and is not stored.
3. Click **Find domains**.

![Verify SDDC Manager](img/m-en/vcf-2.png)

### 4-3. Select the domains
1. Select the domains to assess. Clear the domains that you do not want to assess.
2. Check the vCenter and NSX account of each domain. If a domain uses its own Single Sign-On domain, the domain part of the account differs.
3. Click **Check certificate**.

![Select domains](img/m-en/vcf-3.png)

### 4-4. Save
1. Compare all vCenter and NSX fingerprints.
2. If all of them match, click the **Save environments** button. The button shows how many environments are saved.

![Verify domain certificates](img/m-en/vcf-4.png)

Expected result: one environment is created for each domain. SDDC Manager is registered as a management product of the management domain. To assess VCF Operations and Operations for Logs as well, edit the management domain environment and add them.

### 4-5. Manage environments
1. Check that vCenter, NSX, and management products are correct for each environment.
2. To change an address or account, or to add a management product, click **Edit**. Also use this to verify a new fingerprint after a certificate was replaced.
3. When an environment is no longer needed, click **Delete**.

![Environments](img/m-en/env-list.png)

## 5. Run an assessment
### 5-1. Select the environment
1. Click the environment name at the top and select the environment to assess.
2. Click **Run assessment**.

![Select environment](img/m-en/pick.png)

### 5-2. Enter passwords
1. Enter the vCenter password.
2. Enter the NSX password.
3. Enter the password of each management product.
4. Leave a management product blank to skip it this time. Its settings are shown as Customer check.
5. Click **Start assessment**.

![Enter passwords](img/m-en/scan-1.png)

Passwords are kept in memory only during the assessment and are not stored.

### 5-3. Watch the progress
1. The phases complete from top to bottom. An environment with 10 ESX hosts and 50 VMs takes a little more than one minute.
2. To stop, click **Stop**.

![Progress](img/m-en/scan-2.png)

You can use other pages during the assessment. New results are saved only when every phase is complete, so a failed or stopped assessment leaves the previous results unchanged.

Expected result: the last assessed time changes on the Overview page. If a device or product could not be read, a message at the top shows which one and why.

## 6. Review the results
### 6-1. Overview
1. The first sentence is the most urgent problem. The button on the right opens the related page.
2. Check the security score and grade. The number in the ring is the score out of 100, and the black mark is the target of 90.
3. The six cards next to the score show failed items by priority. Click a card to open the list.
4. In Compliance by area, find the areas with low compliance and click a row to see the failed items in that area.
5. In Mapping to the check categories of the FSC reform plan, check compliance and the number of highest-priority failed items for each category.
6. In Projected score by remediation stage, check the score after each stage of the remediation plan.
7. The four cards below show advisories, settings, the KISA baseline, and customer checks. Click a card to open its details.

![Overview](img/m-en/home.png)

![Compliance by area and mapping to the FSC check categories](img/m-en/score.png)

![Failed items in an area](img/m-en/score-d.png)

The security score is calculated only from items that were evaluated automatically.

| Item | Rule |
|---|---|
| Formula | Sum of weights of passed items ÷ sum of weights of evaluated items × 100 |
| Weights | Highest 5, Recommended 3, Optional 1. Security advisory status and support period of each product count as highest-priority items |
| Excluded | Needs review, Customer check, Not collected, Not applicable. Answers to customer checks are included in the score |
| Grades | A at 90 or higher, B at 80 or higher, C at 60 or higher, D at 40 or higher, E below 40 |
| End of support notice | Shown under the score when a product is past end of general support or reaches it within one year |

The mapping table relates the results of this assessment to the five vulnerability check categories (exposure minimization, authentication and authorization, input validation, security patches, detection and blocking) in the "Plan to Reform the Security Framework of the Entire Financial Sector against Intrusion Threats in the AI Era" announced by the Financial Services Commission of Korea on November 5, 2026. The categories in the plan cover all information systems of a financial company; this table shows only the VMware virtualization area.

| Label | Meaning |
|---|---|
| Advisories not applied | Number of security advisories where the current version is lower than the fixed version. The bar shows severity |
| Settings passed | Passed ÷ (Passed + Failed). Needs review, Customer check, Not collected, and Not applicable are excluded |
| KISA baseline passed | The same calculation for the 25 items of the Korean KISA baseline |
| Awaiting customer check | Number of items that need an answer before they can be judged |
| Defense status by attack scenario | Blocked if every blocking setting passes, Not blocked if none passes, Partly blocked otherwise |

### 6-2. Vulnerabilities
1. Filter by product or result. **Exploited** shows only advisories that were confirmed in real attacks.
2. Click a row to see the details.

![Vulnerabilities](img/m-en/vuln.png)

The details show the current version, fixed version, CVE numbers, exploitation status, and a link to the original advisory.

![Vulnerability details](img/m-en/vuln-d.png)

**Exploited** means that the US CISA confirmed the use in attacks. **Ransomware** means that it was used in ransomware attacks. Fixed versions differ for each advisory, but applying the highest fixed version of a product also resolves the earlier advisories. The target version of each product is in stage 1 of the remediation plan.

### 6-3. Security settings
1. Filter by area, product, or result. Start with **Failed**.
2. Click a row to see the details.

![Security settings](img/m-en/items.png)

The details show the reason, the remediation steps, the official command, and the target devices with their current values. Commands are quoted from the Broadcom guide. Replace variables such as $ESXi with real values, test on one device, and then apply to all.

1. If you cannot change an item for business reasons, enter the reason and click **Record exception**. The item still counts as failed, and the report shows the reason.

![Setting details](img/m-en/items-d.png)

### 6-4. KISA baseline
1. Click a row to see the criteria, the current state, and the evidence.

![KISA baseline](img/m-en/kisa.png)

This is the Korean government baseline for critical infrastructure. Some recommended values differ from the Broadcom baseline. For example, the session timeout is 900 seconds in the Broadcom baseline and 600 seconds in the KISA baseline. The two results are shown separately, and your organization decides which one to follow.

### 6-5. Attack scenario
Check how far each of nine attack scenarios would progress in this environment. The result is calculated from the settings read during the assessment. Nothing is sent to the devices.

1. Select **Attack scenario** in the left menu. The **Attack simulation** tab opens.
2. Select a scenario card. The mark on the card is the result with the current settings.
3. Follow the attack in the figure. A red line is a step that is not blocked, and a shield marks the step where the attack is blocked.
4. In the step cards below the figure, check the settings that block each step and their current state. Click a setting to open the item details.
5. Click **Today** and **After stage 1 actions** to **After stage 4 actions** above the figure to compare the result for each remediation stage.
6. The **Checks by step** tab lists the blocking settings and their state for each of the seven attack steps.

![Attack simulation](img/m-en/sim.png)

| Result | Meaning |
|---|---|
| Reaches the goal | No step has a blocking setting that is compliant |
| May progress | Some steps are only partly compliant or not confirmed |
| Blocked | At least one step has all of its blocking settings compliant |

The same content is in "Attack simulation results" on the Overview, chapter 5 of the PDF report, and the "Attack simulation" sheet of the Excel file.

![Checks by step](img/m-en/path.png)

### 6-6. By asset
1. Click a host or VM to see all of its advisories and settings. Use this to divide the work between owners.

![By asset](img/m-en/asset.png)

### 6-7. Common functions
These functions work the same way on every result screen.

| Function | How to use |
|---|---|
| Download a table | Click **CSV** at the upper right of a table to save the rows shown on the screen as a CSV file. The file keeps the current search and result filter, and the first column contains the item ID |
| Row count and Clear filters | The number of rows shown appears to the right of the search box. Click **Clear filters** to remove all conditions |
| Fixed table header | The column names stay at the top of the screen while you scroll a long table. The arrow button at the lower right returns to the top |
| Detail panel size | Drag the left edge of the detail panel to change its width. Double-click the edge for the default width. The wide view button expands the panel to the full content width |
| Move between details | Use the previous and next buttons or the left and right arrow keys to open the adjacent item in the list. The position in the list is shown next to the buttons |
| Download the detail | The download button in the detail panel saves the content as a text file. The target list is saved as CSV |
| Download a figure | Click **PNG** on a figure in Security enhancement proposal or Assessment history to save it as an image |
| Share by address | The address contains the search conditions and the open detail item. Send the address to open the same view. The browser Back button closes the detail panel first |
| Reload | The search conditions, sort order, open detail panel, and Assistant conversation are kept after a reload |

## 7. Customer check
These items are procedures that cannot be read from a device, or settings that depend on how they are used. Answer them together with the customer.

1. Click **Unanswered** to show only the remaining items. Use the category list to show one product.
2. Select an answer. It is saved immediately and reflected in the results, rates, and reports.
3. Enter the evidence, owner, and planned date in the notes.
4. To send the questions to the customer, save a CSV file with **Download questions**. When the customer returns the file with the last two columns (Answer, Notes) filled in, save all answers at once with **Upload answers**. The Answer column takes Passed, Failed, Not applicable, or Undecided. Do not change the ID in the first column.

![Customer check](img/m-en/ask.png)

| Answer | When to use |
|---|---|
| Passed | The owner confirmed the recommended state. Record the evidence in the notes |
| Failed | Not in the recommended state. The item is added to the remediation plan |
| Not applicable | The feature is not used or the device does not exist |
| Undecided | Not confirmed yet |

## 8. Deliver the report
### 8-1. Environment report
1. Enter the customer, target, author, and report date.
2. Select the report language. It can differ from the display language.
3. Select the report style and check the cover preview on the right.
4. Click **Create** for the PDF report.
5. Click **Create** for the Excel action list.

![Create a report](img/m-en/report.png)

The report style changes the cover and the colors of titles and table headers. The content and page structure are the same. The site report (section 8-2) offers the same styles.

| Style | Cover | Suitable for |
|---|---|---|
| Classic Navy | Navy band cover | Default |
| Executive Slate | Dark full-page cover with a green accent line | Executive reporting |
| Modern Teal | White cover with a teal side band | A lighter look |
| Minimal Mono | Black-and-white cover without color | Black-and-white printing |
| Burgundy | Deep burgundy band cover | Matching the customer's document colors |

![Report style and cover preview](img/m-en/style.png)

If customer check items are unanswered, the cover is marked Interim and the remaining items are listed in section 8.

![PDF report example](img/m-en/pdf.png)

| File | Reader | How to use |
|---|---|---|
| PDF report | Decision makers and owners | Explain the status with section 1 (security score, compliance by area, mapping to the FSC check categories), agree on the schedule with section 7, and discuss next steps with the action plan at the end of section 9 |

![Example pages of the action plan](img/m-en/pdf-plan.png)

| Action list (Excel) | Remediation owners | Fill in the owner, target date, and status. The target list sheet shows the devices to change |

### 8-2. Compare environments and create a site report
Use this when you assessed more than one environment.

1. Open **All environments** and compare versions, advisories not applied, and pass rates.
2. Click **Open** to go to the Overview of that environment.
3. Click **Site report** to combine all results into one PDF.

![All environments](img/m-en/site.png)

In the Site report dialog:

1. Enter the cover details and the report language.
2. Click **Create PDF**.

![Create a site report](img/m-en/site-1.png)

The site report contains the status of each environment, products and versions, the advisories to apply first with the affected environments, and a comparison of failed settings. Evidence and remediation steps are in each environment report.

![Site report example](img/m-en/site-2.png)

Reports contain device names and unpatched vulnerabilities. Deliver them only through the secure channel that the customer specified.

## 9. Remediate and reassess
### 9-1. Remediation plan
1. Click a stage to see its items.

![Remediation plan](img/m-en/plan.png)

| Stage | Content | How to proceed |
|---|---|---|
| Stage 1, immediately | Security patches | Start with products that have exploited vulnerabilities. Check compatibility and backups first |
| Stage 2, 1-2 weeks | Settings with low service impact | Test on one host and then apply to all |
| Stage 3, 1-2 months | Settings that need verification | Find out how they are used and what must be allowed first |
| Stage 4, separate plan | Architecture changes | Items that need hardware or network changes |

In a VCF environment, do not patch products one by one. Follow the VCF lifecycle management procedure.

### 9-2. Security enhancement proposal
After fixing the findings, review the recommended configurations that make an attack harder. Nothing on this page is included in the pass and fail counts.

1. Select **Security enhancement proposal** in the left menu.
2. On **Overview**, check the adoption state of the six recommended configurations and the defence for each attack stage.
3. On **Recommended**, select a configuration and review the figure and the capability table. Numbers in the figure are the capability numbers in the table, and their colour shows the adoption state in this environment.
4. Select a capability row to see the evidence found in this environment, supported versions, licensing, and the official documentation.
5. On **Roadmap**, review the measures by period, and select a row to see prerequisites and steps.

On **Product proposals**, select a product to see the evidence found in this environment, a figure of the defence for each attack stage before and after adoption, the adoption journey (proof of concept, build, rollout, and checking the result), the screens and metrics that show the result, and the prerequisites. On **PQC readiness**, check the TLS profiles of vCenter and ESX, the key exchange groups and certificate algorithms of Avi virtual services, the readiness state, and what to do now.

![Product proposals](img/m-en/boost-sol.png)

![PQC readiness](img/m-en/boost-pqc.png)

![Security enhancement proposal overview](img/m-en/boost.png)

![Recommended configuration](img/m-en/boost-cfg.png)

Read the adoption states as follows.

| State | Meaning |
|---|---|
| In use | A capability confirmed to be in use in this environment |
| Partly in use | A capability applied to only some targets |
| Ready to use | A capability that works with the current version and licence |
| Preparation needed | A version upgrade or a hardware prerequisite comes first |
| Separate license | An additional product or service is needed |
| Needs review | The assessment could not read it, so an owner must confirm |

The **Action plan** tab shows the six-step adoption review process and the proof-of-concept (PoC) plans, ordered by the number of failed findings in this environment; the first three are marked as priority. Click a row to see the purpose, scope, success criteria, customer preparation, common questions, and the decision after the PoC. Durations and success criteria are proposals and are fixed for the customer environment in the result briefing and the workshop.

![Action plan](img/m-en/boost-poc.png)

![PoC plan details](img/m-en/boost-poc-d.png)

The same content is in chapter "9. Security enhancement proposal" of the PDF report and in the Excel sheets for capabilities, measures, PoC plans, and the adoption process. Supported versions and licensing follow Broadcom public documentation as of December 2026, so confirm your contract and version before adoption.

### 9-3. Compare after reassessment
After remediation, run the assessment again as described in section 5 and compare in **History**.

1. Select the earlier assessment as the baseline. Check that the Resolved items match your changes and that nothing is Newly failed.
2. Check in the chart that the number of failed items goes down.

![History](img/m-en/hist.png)

## 10. Criteria and records
### 10-1. Assessment criteria
1. Open **Security controls** to see every control with its recommended value and result.
2. Open **Method and limitations** to see what each result means and what was not assessed.

![Assessment criteria](img/m-en/basis.png)

The baseline data is the edition included in the product. Check the dates in **Reference sources**, and apply advisories published later with a baseline update file (section 10-3).

### 10-2. Audit log
The audit log records logins, environment changes, assessments, and report downloads with the time and source address. Use it when the customer asks for the usage history.

![Audit log](img/m-en/audit.png)

### 10-3. Update the assessment baseline
Advisories and the exploited-vulnerability list keep growing. Upload the baseline update file (.vsb) provided by your product source to evaluate against the latest baseline without an internet connection. Only the administrator (admin) can do this.

1. In the **System** menu, click **Upload update file** under the assessment baseline. The same button is in **Assessment criteria > Reference sources**.
2. Select the .vsb file.
3. Check the file name and the current baseline date in the confirmation dialog, and click **Upload**.

![System page](img/m-en/system.png)

![Update file confirmation](img/m-en/base-dlg.png)

| Item | Description |
|---|---|
| Updated | Broadcom security advisories (VMSA) and the US CISA Known Exploited Vulnerabilities catalog |
| Not updated | Security configuration controls (Security Configuration Guide, KISA) and own checks. These change with a product upgrade (section 10-4) |
| Stored results | Evaluated again against the new baseline without connecting to the devices |
| Rejected files | A file with an invalid signature, or a file that is not newer than the current baseline |
| Update notice | Shown when the baseline date is more than 60 days old |
| Revert | Click **Revert to built-in edition** to evaluate against the baseline before the update |
| Records | Updates, reverts, and rejected files are written to the audit log |

The baseline cannot be changed while an assessment is running. Upload the file after it finishes.

### 10-4. Upgrade the product
A new version is applied with an upgrade file (.vup). Registered environments, results, history, answers, accounts, and two-step verification are kept. Only the administrator (admin) can do this.

1. In the **System** menu, click **Upload upgrade file** under the product upgrade.
2. Select the .vup file and click **Upgrade** in the confirmation dialog.
3. The service stops for about one minute. Keep the dialog open until the new version appears, and log in again.
4. Check the current version and the last upgrade result in the **System** menu.

| Item | Description |
|---|---|
| Rejected files | A file with an invalid signature, or a file that is not newer than the current version |
| On failure | If the new version does not start, the previous version is restored automatically and the result is shown on the System page |
| Scope | The assessment program and the baseline. Operating system security patches are provided as a new OVA |
| From the console | If the web console is not available, run `sudo vmsec-upgrade /path/file.vup` on the VM console |

### 10-5. Assistant
Click the **Assistant** button at the top right to open the Assistant. You can look up advisories and the results of this environment by asking questions. Answers are built only from the advisories and assessment results on the appliance, and nothing is sent outside.

![Assistant](img/m-en/assist.png)

| Example question | Answer |
|---|---|
| Does VMSA-2026-0006 affect this environment? | The advisory, whether it was exploited, the status in this environment, and the target version |
| A CVE number | The advisory that contains the CVE |
| What should I fix first? | The priority order of the remediation plan |
| Are any ransomware-exploited vulnerabilities left? | Unpatched advisories exploited in real attacks |
| Show unpatched advisories for vCenter | Installed versions, unpatched advisories, and failed settings of the product |
| A host name, setting name, or KISA item number | Failed items on that target, or the status and action of that item |

Click the link under an answer to open the related result page. An advisory number that is not in the baseline is reported as not found, so update the baseline first for advisories published after the baseline date.

![Answer to a priority question](img/m-en/assist-2.png)

#### Built-in AI (model pack)
After a model pack is uploaded, an AI model runs inside the appliance, and the Assistant shows an answer written from the same supporting data above the supporting tables. Questions and data do not leave the appliance. This is a Preview feature, and the Assistant still answers from the built-in data without a model pack.

![Built-in AI model pack](img/m-en/ai-pack.png)

| Item | Description |
|---|---|
| Model pack | Provided separately from the product. One .tar file that holds one model file (.gguf), model.json, and LICENSE.txt. 8 GB or smaller |
| Recommended model | Qwen3.5-9B Q4_K_M (Apache-2.0, about 5.7 GB) |
| VM resources | 10 vCPU and 14 GB of memory for the recommended model. Power off the VM, increase them in vCenter, and power it on. If they are short, turning the AI on is refused with the amount to add |
| Disk | At least 2 GB must remain after the upload. Otherwise the upload is refused |
| Checks on upload | Only the built-in administrator (admin) can upload. The SHA-256 is calculated while the file is received, and the model is not installed if it differs from the value in model.json |
| Scope of answers | Answers not only about results and advisories but also about screens, terms, how to use the product, and general questions unrelated to security. Ask "what is this screen" and it explains the screen you are on |
| Follow-up questions | Uses the previous three questions and answers to understand a follow-up |
| Window position and size | The buttons in the title bar dock the window to the left, top, bottom, or right of the screen, or float it. Drag a floating window by its title bar; drag it to a screen edge to dock it again. The separate-window button moves the Assistant to a new browser window; closing that window or selecting Dock back returns it to the main screen with the conversation. Drag the edges and corners to resize. The browser remembers the position and size |
| Limits of general answers | Answers from what the model knows and can be wrong. It does not connect to the internet, so it cannot answer live information such as weather or news |
| Answers about the product | Found in the manual, criteria document, and glossary included in the product; the sections used are shown below the answer |
| What it does not invent | An advisory number, CVE number, or fixed version is stated only when it is in the data. Otherwise it asks for an advisory number or product name |
| Response time | The answer from the built-in data is shown at once, and the AI answer appears above it when it is ready. It can take 1 to 3 minutes on a CPU-only VM |
| Runtime | Starts when a question arrives and stops after 10 minutes without a question to return its memory. Reachable only from inside the appliance |
| Answer check | Sentences that contain a number, version, or identifier that is not in the supporting data are not shown. Check an AI answer against the supporting tables before you act |
| Records | The audit log records the model pack installation (name, size, SHA-256, licence), turning on and off, deletion, and that a question was asked. The question text is not recorded |

Use it in this order.

1. On the **System** page, under AI Assistant, select **Upload model pack** and choose the model pack file. Progress is shown during the upload.
2. Check that the model name, licence, and SHA-256 match the values you received.
3. Select **Turn on built-in AI**.
4. Ask a question in the Assistant. The answer from the built-in data appears first, and the AI answer appears above it shortly after.

Prepare the model pack on a PC with internet access and bring it in.

```
1. Download one .gguf file and the LICENSE file from the model repository.
2. Calculate the SHA-256 of the .gguf file and write it to sha256 in model.json.
   {"name": "Qwen3.5-9B", "version": "Q4_K_M", "license": "Apache-2.0", "source_url": "<model repository address>", "sha256": "<64 characters>"}
3. tar -cf model-pack.tar <model>.gguf model.json LICENSE.txt
```

#### External AI server
If the customer has an internal AI server with GPUs, the administrator can register it under **External AI server** on the System page. This is optional and is not used together with the built-in AI.

![External AI server](img/m-en/assist-cfg.png)

| Item | Description |
|---|---|
| Server address | The address of an AI server with an OpenAI-compatible API |
| Model name, API key | The values used by that server. The API key is not shown again after it is saved |
| When connected | The AI model turns the same supporting data into sentences, shown above the supporting tables |
| Data sent | The question and the supporting data (including device names, versions, and unpatched vulnerabilities). Register only a server that the customer manages |
| When the server does not answer | Only the answer from the built-in data is shown |
| Records | The audit log records that a question was asked, not its content |

## 11. Finish
After you delivered the report and finished the reassessment, delete the customer data.

1. In **Environments**, click **Delete** for the environment, and click **Delete** again in the dialog. The connection details, results, history, and answers are deleted and cannot be recovered.

![Delete environment](img/m-en/del.png)

Then disable the assessment accounts or change their passwords. If you do not plan to use the appliance again, delete the VM.

## 12. Troubleshooting
| Symptom | Cause | Action |
|---|---|---|
| Could not connect | Address, DNS, or firewall problem | Register by IP address to compare, and check the port |
| The certificate differs from the registered one | The certificate was replaced, or another device responds | Ask the device administrator, then edit the environment and verify the new fingerprint |
| The account or password is incorrect | Wrong account format or password | Check that the same account can sign in to the device. Repeated attempts can lock the account |
| Only a management product could not be read | Wrong password or blocked port for that product | The other results are saved. Fix the cause and run the assessment again |
| Could not read the domain list | The SDDC Manager account lacks privileges | Use an account with the ADMIN role |
| Many items are Not collected | The account lacks privileges | Use an account with the Administrator role |
| Only the login policy is Not collected | TCP 636 is blocked | Allow the port and run the assessment again |
| Login is locked | Five failed attempts | Log in again after the time shown on the page |
| The signature of an update file is invalid | The file is damaged, or it is a different kind of file | Get the file again and upload it. The baseline uses .vsb and the product upgrade uses .vup |
| The file is not newer than the current baseline | The same or a newer baseline is already in use | No action. Check the baseline date on the System page |
| The upgrade could not be applied | The new version did not start and the previous version was restored | You can keep using the previous version. Contact your product source with the reason shown on the page |

## 13. Cautions
- Passing every item does not mean that there was no breach. If you suspect a breach, do not power off the device. Preserve it and investigate.
- If a running VM that is not in the inventory is reported, do not delete it or power it off. Inform the security team first.
- Download the reports before you delete an environment.
