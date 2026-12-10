# ESA Services: WhatsApp + Email Automation (Brahmanbaria)

Stack: **n8n** (self-hosted) + **WhatsApp Business Cloud API** + **Gemini** (AI replies) + **ElevenLabs** (voice notes) + **SMTP email** + **Google Sheets** (lead CRM).

| File | Purpose |
|---|---|
| `docker-compose.yml`, `Caddyfile`, `.env.example` | One-command server: n8n + Postgres + automatic HTTPS |
| `workflows/01-whatsapp-ai-lead-bot.json` | Ad click / WhatsApp message → Gemini qualifies in Bangla → reply → Google Sheet → hot-lead email alert to counselor |
| `workflows/02-lead-form-email-nurture.json` | Website/Meta lead form → Sheet → 3-email nurture (day 0, 1, 4) |
| `workflows/03-elevenlabs-voice-reply.json` | `POST /webhook/send-voice {to, text}` → ElevenLabs Bangla voice → WhatsApp voice message |
| `budget-calculator.html` | Open in a browser. Monthly cost in USD and BDT, cost per lead and per signed client |

## Setup (about half a day)

1. **Server**: rent an Ubuntu VPS (2 vCPU / 4 GB). Point a DNS name (e.g. `n8n.yourdomain.com`) at it. Install Docker.
2. `cp .env.example .env`, fill it in, then `docker compose up -d`. Open `https://n8n.yourdomain.com` and create the owner account.
3. **WhatsApp Cloud API**: Meta Business Manager → verify the business → developers.facebook.com → create app → add WhatsApp → add and verify the branch's phone number (it must not be registered on the normal WhatsApp app) → create a **System User permanent token** → copy token and Phone Number ID into `.env`.
4. **Webhook**: in the Meta app → WhatsApp → Configuration → callback URL `https://n8n.yourdomain.com/webhook/whatsapp`, verify token = `WA_VERIFY_TOKEN`, subscribe to the `messages` field.
5. **Gemini**: aistudio.google.com → Get API key → `GEMINI_API_KEY`. Enable billing before real traffic (the free tier is rate limited and may use data for training).
6. **ElevenLabs**: create a key, pick a voice that speaks Bangla well (test in the Voice Library) → `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`.
7. **Google Sheet** named "ESA Leads", tab `Leads`, header row: `phone, name, country, trade, district, passport_valid, score, hot, handoff, ad_id, last_message, updated_at`. Put its ID in `SHEET_ID`.
8. **n8n credentials**: add *Google Sheets OAuth2* and *SMTP* (Gmail app password or Brevo SMTP). Import the 3 workflows (Workflows → Import from file), open each Sheets/Email node, select the credentials, **Activate**.
9. **Click-to-WhatsApp ads**: in Ads Manager choose Engagement/Leads → destination WhatsApp → pick the number. The `referral` data in the message fills `ad_id` so you can see which ad produced which lead.
10. **Templates**: in WhatsApp Manager create and get approved utility/marketing templates (visit reminder, document checklist). Messages sent after 24 hours of silence must use a template.

## Safety rules built in
- The bot never promises visas/jobs/salaries and never asks for passports, NID or payments in chat.
- Money questions, complaints and unclear cases go to a human (`handoff`) with an email alert.
- Chat logs in n8n are pruned after 30 days (`EXECUTIONS_DATA_MAX_AGE`).
- Use only your real BMET licence number and real demand letters in ads and replies.

## Known limits / things to check
- Workflow 1 keeps chat memory in n8n workflow static data (fine for hundreds of chats, move to Postgres/Redis for thousands).
- Voice notes use Opus output. If WhatsApp rejects the upload, change `output_format` to `mp3_44100_128` and the upload type to `audio/mpeg` (it will show as an audio file, not a voice bubble).
- Workflows were syntax- and logic-checked offline, not run against live Meta/Gemini/ElevenLabs accounts. Run the test in step 8 with your own phone first.
- Prices in the calculator are editable estimates. Confirm current rates with each vendor.
