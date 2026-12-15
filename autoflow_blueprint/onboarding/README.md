# AutoFlow Client Onboarding Kit (v2)

Client-facing documents in the AutoFlow brand: ink cover band, wordmark, step tracker, numbered sections, fill-in boxes.
Live copies are in Google Drive: AutoFlow / Client Onboarding Kit
https://drive.google.com/drive/folders/1826c-zdRIkZjkUa6jcQL1MWiVtvHEEWg

## The eight steps and their documents

| Step | Folder | Document | Type | Who fills it |
|---|---|---|---|---|
| 0 | 0 Start here | 0.1 Welcome and Onboarding Roadmap | Doc | Client reads |
| 0 | 0 Start here | 0.2 Onboarding Tracker | Sheet | AutoFlow, with the client |
| 1 | 1 Prepare | 1.1 Pre-Discovery Questionnaire | Doc | Client |
| 2 | 2 Discover | 2.1 Discovery Call Guide | Doc | AutoFlow, on the call |
| 2 | 2 Discover | 2.2 Discovery Summary | Doc | AutoFlow, after the call |
| 3 | 3 Define | 3.1 Business Requirements Workbook (9 tabs) | Sheet | Both, on a call |
| 4 | 4 Design | 4.1 Solution Design Summary | Doc | AutoFlow, client approves |
| 4 | 4 Design | 4.2 Approval Email | Doc | AutoFlow sends |
| 5 | 5 Connect | 5.1 Access and Credentials Checklist | Sheet | Both, on the access call |
| 5 | 5 Connect | 5.2 Access Setup Guide | Doc | Client's tool admin follows it |
| 6 | 6 Test | 6.1 Testing Checklist | Sheet | Client |
| 7 | 7 Launch | 7.1 Go-Live Checklist | Doc | AutoFlow, client watching |
| 7 | 7 Launch | 7.2 Handover Guide | Doc | AutoFlow |
| 8 | 8 Review | 8.1 30-Day Review | Doc | Both |
| 8 | 8 Review | 8.2 Change Request | Doc | Client asks, AutoFlow assesses |
| - | Internal | I.1 Onboarding Playbook | Doc | AutoFlow only |
| - | Internal | I.2 Account Health Scorecard | Sheet | AutoFlow only |

## Three things kept apart

- **Information** goes in 3.1 Business Requirements Workbook. Tool names are fine. No passwords.
- **Access** is tracked in 5.1 and explained in 5.2. The client types every secret into their own account on a call.
- **Decisions** are the approval email (4.2), the Sign-off tab of 6.1 and the Go-Live Checklist (7.1).

## Rebuild

```
cd onboarding/kit_v2
python3 build_docs.py      # docs/*.html
python3 build_sheets.py    # sheets/*.xlsx   (needs openpyxl and Pillow)
```

Upload each file to Drive with conversion on (HTML becomes a Google Doc, XLSX becomes a Google Sheet).

**Check the fonts after every Doc upload.** Google's HTML import sometimes drops Archivo and IBM Plex Mono and falls back to Arial
(5 of 12 uploads did on 8 Dec 2026). Export the new Doc as HTML and look for `font-family:"Archivo"`. If it is missing, upload again.

## For a new client

Copy the whole Drive folder, rename it "[Client] Onboarding", share folders 0 to 8 with the client and keep Internal private.
I.1 Onboarding Playbook has the step-by-step, and a table that maps each workbook tab to the blueprint's `settings` keys.

`archive_v1/` holds the first plain versions.
