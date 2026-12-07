# Bengali B2B visa-agency outreach: setup

The goal is to ask 100 Bangladeshi visa-processing agencies, in Bengali, for B2B / agent rates on all visa services. Replies flow into HubSpot and you get an alert.

```
Google Sheet "Leads"  ──►  01 sender (Sun–Thu 10:30 BST, 20/day, 1–3 min apart)
        ▲                         │ Gmail
        │                         ▼
        ├──── 02 reply catcher (polls Gmail every 5 min) ──► HubSpot contact + alert email
        │         "STOP" → status=unsubscribed, never mailed again
        └──── 03 follow-up (Sun–Thu 11:30, once, 4 days after no reply)
```

## 0. Status (7 Dec 2026)
- 7 agencies with verified emails were emailed from Gmail on 7 Dec (`status=sent`).
- 88 agencies from Apollo have a website but no email yet (`status=needs_email`). Workflow **00** visits each website and its /contact page every working morning, picks the best public email and sets `status=new`. Workflow 01 then mails them automatically.

## 1. Lead sheet
Import `leads.csv` into a Google Sheet tab named **Leads**. Keep the header row, because the workflows match rows on the `email` column.
`status` takes the values `needs_email`, `no_email_found`, `new`, `sent`, `replied` or `unsubscribed`. Only `new` rows are mailed.

## 2. n8n
1. Run `python3 build_workflows.py` if you changed anything, then import the three files from `n8n/`.
2. In each **Config** node, set `senderName`, `senderCompany`, `senderWhatsApp`, `alertEmail` and `sheetId`.
3. Attach credentials: Gmail OAuth2, Google Sheets OAuth2, and a HubSpot Private App token with `crm.objects.contacts.write`.
4. Activate 02 first, then 01 and 03.

## 3. Deliverability (important for 100 cold emails)
- Send from a domain mailbox (Google Workspace) with SPF, DKIM and DMARC set, not a fresh @gmail.com.
- Keep `dailyLimit` at 20 for the first week. 100 agencies take 5 working days.
- Every email has a Bengali "reply STOP" line. 02 honours it automatically.

## 4. WhatsApp
Cold business-initiated WhatsApp messages break Meta's policy and get numbers banned. Use WhatsApp only after an agency replies. The approved-template text is in `messages-bn.md`.
