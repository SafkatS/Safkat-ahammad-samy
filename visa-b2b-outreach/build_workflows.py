#!/usr/bin/env python3
"""Generates importable n8n workflows for the Bengali B2B visa-agency outreach.

  01-outreach-sender.json   weekdays 10:30 Dhaka: send first email to N new leads, paced
  02-reply-catcher.json     Gmail trigger: mark replied / unsubscribed, push to HubSpot, alert you
  03-follow-up.json         weekdays 11:30 Dhaka: one follow-up after 4 days of silence

Run:  python3 build_workflows.py
No secrets live here; attach credentials marked REPLACE_ME in n8n.
"""
import json, os, uuid

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "n8n")
os.makedirs(OUT, exist_ok=True)

CRED_GMAIL = {"gmailOAuth2": {"id": "REPLACE_ME", "name": "Gmail (outreach sender)"}}
CRED_SHEETS = {"googleSheetsOAuth2Api": {"id": "REPLACE_ME", "name": "Google Sheets"}}
CRED_HUBSPOT = {"hubspotAppToken": {"id": "REPLACE_ME", "name": "HubSpot Private App"}}

CONFIG_JS = r"""// ⚙ Edit once after import.
return [{ json: { cfg: {
  senderName: 'ESA Services Ltd টিম',
  senderCompany: 'ESA Services Ltd',
  senderWhatsApp: '+8801XXXXXXXXX',
  alertEmail: 'REPLACE_YOUR_EMAIL',
  sheetId: 'REPLACE_GOOGLE_SHEET_ID',
  sheetTab: 'Leads',
  dailyLimit: 20,          // keep low for a fresh Gmail account (warm-up)
  followUpAfterDays: 4,
  maxFollowUps: 1
}}}];"""

SUBJECT = "বি২বি অংশীদারিত্ব – সকল ভিসা সেবার এজেন্ট রেট জানতে চাই | "
SERVICES = ["টুরিস্ট / ভিজিট ভিসা", "ওয়ার্ক পারমিট ও এমপ্লয়মেন্ট ভিসা (মধ্যপ্রাচ্য, ইউরোপ, এশিয়া)",
            "স্টুডেন্ট ভিসা", "বিজনেস ভিসা", "ফ্যামিলি / ডিপেন্ডেন্ট ভিসা", "ই-ভিসা ও ট্রানজিট ভিসা",
            "অ্যাপয়েন্টমেন্ট বুকিং, ডকুমেন্ট অ্যাটেস্টেশন ও সংশ্লিষ্ট অন্যান্য সেবা"]
ASKS = ["দেশ ও ভিসার ধরন অনুযায়ী এজেন্ট রেট (এম্বাসি ফি সহ ও ছাড়া)", "প্রসেসিং সময়",
        "প্রয়োজনীয় কাগজপত্রের তালিকা", "পেমেন্টের শর্তাবলি ও নিয়মিত ফাইলের জন্য ভলিউম ডিসকাউন্ট",
        "আপনাদের লাইসেন্স / সদস্যপদ (ATAB, BAIRA, IATA ইত্যাদি)"]

RENDER_FIRST_JS = r"""const cfg = $('Config').first().json.cfg;
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const services = %s, asks = %s;
const now = new Date().toISOString();
return $input.all().map(({ json: l }) => ({ json: {
  ...l,
  to: String(l.email).trim(),
  subject: %s + cfg.senderCompany,
  html: `<div style="font-family:'Noto Sans Bengali',Arial,sans-serif;font-size:15px;line-height:1.7">
<p>প্রিয় ${esc(l.agency_name)} টিম,</p>
<p>আসসালামু আলাইকুম। আশা করি ভালো আছেন।</p>
<p>আমি ${esc(cfg.senderName)}, ${esc(cfg.senderCompany)} থেকে লিখছি। আমাদের গ্রাহকদের ভ্রমণ, কর্মসংস্থান, শিক্ষা ও ব্যবসায়িক ভিসার প্রয়োজনে আমরা একটি বিশ্বস্ত ভিসা প্রসেসিং পার্টনারের সাথে দীর্ঘমেয়াদি বি২বি সম্পর্ক গড়ে তুলতে চাই।</p>
<p>নিচের সেবাগুলোর জন্য আপনাদের বি২বি / এজেন্ট রেট জানালে কৃতজ্ঞ থাকব:</p>
<ol>${services.map(s => `<li>${s}</li>`).join('')}</ol>
<p>প্রস্তাবে অনুগ্রহ করে উল্লেখ করুন:</p>
<ul>${asks.map(s => `<li>${s}</li>`).join('')}</ul>
<p>রেট শিট পেলেই আমরা দ্রুত আলোচনা শুরু করতে প্রস্তুত। এই ইমেইলের রিপ্লাই দিন অথবা হোয়াটসঅ্যাপে যোগাযোগ করুন: <b>${esc(cfg.senderWhatsApp)}</b></p>
<p>ধন্যবাদান্তে,<br>${esc(cfg.senderName)}<br>${esc(cfg.senderCompany)}<br>ফোন / হোয়াটসঅ্যাপ: ${esc(cfg.senderWhatsApp)}</p>
<p style="color:#888;font-size:12px">এ ধরনের ইমেইল আর না পেতে চাইলে "STOP" লিখে রিপ্লাই দিন।</p></div>`,
  status: 'sent', sent_at: now
}}));""" % (json.dumps(SERVICES, ensure_ascii=False), json.dumps(ASKS, ensure_ascii=False),
            json.dumps(SUBJECT, ensure_ascii=False))

PICK_NEW_JS = r"""const cfg = $('Config').first().json.cfg;
const ok = e => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(e || '').trim());
return $input.all()
  .filter(i => String(i.json.status || 'new').toLowerCase() === 'new' && ok(i.json.email))
  .slice(0, cfg.dailyLimit);"""

PICK_FOLLOWUP_JS = r"""const cfg = $('Config').first().json.cfg;
const cutoff = Date.now() - cfg.followUpAfterDays * 864e5;
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
return $input.all()
  .filter(i => i.json.status === 'sent' && Number(i.json.followups || 0) < cfg.maxFollowUps
            && i.json.sent_at && Date.parse(i.json.sent_at) < cutoff)
  .slice(0, cfg.dailyLimit)
  .map(({ json: l }) => ({ json: { ...l, to: String(l.email).trim(),
    subject: 'Re: বি২বি অংশীদারিত্ব – সকল ভিসা সেবার এজেন্ট রেট জানতে চাই',
    html: `<div style="font-family:'Noto Sans Bengali',Arial,sans-serif;font-size:15px;line-height:1.7">
<p>প্রিয় ${esc(l.agency_name)} টিম,</p>
<p>আসসালামু আলাইকুম। আমার আগের ইমেইলটি আবার মনে করিয়ে দিচ্ছি। সকল ভিসা সেবার জন্য আপনাদের বি২বি রেট শিট বা প্রস্তাব পেলে আমরা কাজ শুরু করতে আগ্রহী।</p>
<p>শুধু একটি রেট শিট (PDF / Excel) পাঠালেই চলবে, অথবা হোয়াটসঅ্যাপে কথা বলতে পারেন: <b>${esc(cfg.senderWhatsApp)}</b></p>
<p>ধন্যবাদান্তে,<br>${esc(cfg.senderName)}, ${esc(cfg.senderCompany)}</p>
<p style="color:#888;font-size:12px">এ ধরনের ইমেইল আর না পেতে চাইলে "STOP" লিখে রিপ্লাই দিন।</p></div>`,
    followups: Number(l.followups || 0) + 1, followed_up_at: new Date().toISOString()
  }}));"""

PARSE_REPLY_JS = r"""const m = $input.first().json;
const from = String(m.from?.value?.[0]?.address || m.from || '').toLowerCase().match(/[^\s<>"]+@[^\s<>"]+/)?.[0] || '';
const text = String(m.text || m.snippet || '');
const stop = /^\s*(stop|unsubscribe|বন্ধ)\b/i.test(text);
return [{ json: { email: from, status: stop ? 'unsubscribed' : 'replied',
  replied_at: new Date().toISOString(), notes: text.slice(0, 300), subject: m.subject || '' } }];"""


class WF:
    def __init__(self, name):
        self.name, self.nodes, self.conn = name, [], {}

    def node(self, name, type_, params, pos, version, creds=None, **extra):
        n = {"parameters": params, "id": str(uuid.uuid4()), "name": name,
             "type": type_, "typeVersion": version, "position": pos}
        if creds:
            n["credentials"] = creds
        n.update(extra)
        self.nodes.append(n)
        return name

    def link(self, a, b, out=0):
        outs = self.conn.setdefault(a, {"main": []})["main"]
        while len(outs) <= out:
            outs.append([])
        outs[out].append({"node": b, "type": "main", "index": 0})

    def chain(self, *names):
        for a, b in zip(names, names[1:]):
            self.link(a, b)

    def save(self, fname):
        data = {"name": self.name, "nodes": self.nodes, "connections": self.conn,
                "settings": {"executionOrder": "v1", "timezone": "Asia/Dhaka"}, "active": False}
        with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def cron(wf, expr, pos):
    return wf.node("Schedule", "n8n-nodes-base.scheduleTrigger",
                   {"rule": {"interval": [{"field": "cronExpression", "expression": expr}]}}, pos, 1.2)


def config(wf, pos):
    return wf.node("Config", "n8n-nodes-base.code", {"jsCode": CONFIG_JS}, pos, 2)


def read_sheet(wf, pos):
    return wf.node("Read leads", "n8n-nodes-base.googleSheets", {
        "operation": "read",
        "documentId": {"__rl": True, "mode": "id", "value": "={{ $('Config').first().json.cfg.sheetId }}"},
        "sheetName": {"__rl": True, "mode": "name", "value": "={{ $('Config').first().json.cfg.sheetTab }}"},
        "options": {}}, pos, 4.5, CRED_SHEETS, alwaysOutputData=False)


def update_sheet(wf, name, cols, pos, src="$('One at a time').item.json"):
    return wf.node(name, "n8n-nodes-base.googleSheets", {
        "operation": "update",
        "documentId": {"__rl": True, "mode": "id", "value": "={{ $('Config').first().json.cfg.sheetId }}"},
        "sheetName": {"__rl": True, "mode": "name", "value": "={{ $('Config').first().json.cfg.sheetTab }}"},
        "columns": {"mappingMode": "defineBelow", "matchingColumns": ["email"],
                    "value": {c: "={{ %s.%s }}" % (src, c) for c in ["email"] + cols}},
        "options": {}}, pos, 4.5, CRED_SHEETS)


def gmail_send(wf, name, pos):
    return wf.node(name, "n8n-nodes-base.gmail", {
        "sendTo": "={{ $json.to }}", "subject": "={{ $json.subject }}", "message": "={{ $json.html }}",
        "options": {"appendAttribution": False, "senderName":
                    "={{ $('Config').first().json.cfg.senderName }} | {{ $('Config').first().json.cfg.senderCompany }}"}},
        pos, 2.1, CRED_GMAIL, onError="continueRegularOutput")


def paced_loop(wf, src, render_name, send_name, upd, x):
    """Loop Over Items → send → mark sheet → random 60–180 s pause → next."""
    loop = wf.node("One at a time", "n8n-nodes-base.splitInBatches", {"batchSize": 1, "options": {}}, [x, 0], 3)
    wf.link(src, loop)
    wf.link(loop, send_name, out=1)
    wf.chain(send_name, upd)
    pause = wf.node("Human-like pause", "n8n-nodes-base.wait",
                    {"amount": "={{ Math.floor(60 + Math.random() * 120) }}", "unit": "seconds"}, [x + 660, 120], 1.1,
                    webhookId=str(uuid.uuid4()))
    wf.link(upd, pause)
    wf.link(pause, loop)


# ── 01 sender ──────────────────────────────────────────────────────────────
w = WF("Visa B2B 01 – Bengali outreach sender")
cron(w, "30 10 * * 0-4", [0, 0])          # Sun–Thu, Bangladesh work week
config(w, [220, 0])
read_sheet(w, [440, 0])
w.node("Pick today's new leads", "n8n-nodes-base.code", {"jsCode": PICK_NEW_JS}, [660, 0], 2)
w.node("Render Bengali email", "n8n-nodes-base.code", {"jsCode": RENDER_FIRST_JS}, [880, 0], 2)
w.chain("Schedule", "Config", "Read leads", "Pick today's new leads", "Render Bengali email")
gmail_send(w, "Send email", [1320, 120])
update_sheet(w, "Mark sent", ["status", "sent_at"], [1540, 120])
paced_loop(w, "Render Bengali email", None, "Send email", "Mark sent", 1100)
w.save("01-outreach-sender.json")

# ── 02 reply catcher ──────────────────────────────────────────────────────
w = WF("Visa B2B 02 – Reply catcher → Sheet + HubSpot + alert")
w.node("New reply", "n8n-nodes-base.gmailTrigger", {
    "pollTimes": {"item": [{"mode": "everyX", "value": 5, "unit": "minutes"}]},
    "simple": False,
    "filters": {"q": "in:inbox subject:(বি২বি অংশীদারিত্ব) -from:me"}, "options": {}}, [0, 0], 1.2, CRED_GMAIL)
config(w, [220, 0])
w.node("Parse reply", "n8n-nodes-base.code", {"jsCode": PARSE_REPLY_JS.replace("$input.first()", "$('New reply').first()")}, [440, 0], 2)
update_sheet(w, "Mark replied", ["status", "replied_at", "notes"], [660, 0], src="$('Parse reply').first().json")
w.node("Interested?", "n8n-nodes-base.if", {"conditions": {
    "options": {"caseSensitive": True, "typeValidation": "strict", "version": 2},
    "conditions": [{"leftValue": "={{ $('Parse reply').first().json.status }}", "rightValue": "replied",
                    "operator": {"type": "string", "operation": "equals"}}], "combinator": "and"}, "options": {}},
       [880, 0], 2.2)
w.node("HubSpot contact", "n8n-nodes-base.hubspot", {
    "authentication": "appToken", "resource": "contact", "operation": "upsert",
    "email": "={{ $('Parse reply').first().json.email }}",
    "additionalFields": {"companyName": "={{ $('Mark replied').first().json.agency_name || '' }}",
                         "lifeCycleStage": "lead", "leadStatus": "OPEN",
                         "message": "B2B visa partner – replied to Bengali outreach"}},
       [1100, -80], 2.1, CRED_HUBSPOT, onError="continueRegularOutput")
w.node("Alert me", "n8n-nodes-base.gmail", {
    "sendTo": "={{ $('Config').first().json.cfg.alertEmail }}",
    "subject": "=🟢 Visa agency replied: {{ $('Parse reply').first().json.email }}",
    "emailType": "text",
    "message": "={{ $('Parse reply').first().json.email }} replied:\n\n{{ $('Parse reply').first().json.notes }}\n\nOpen the thread in Gmail and answer within 1 hour.",
    "options": {"appendAttribution": False}}, [1320, -80], 2.1, CRED_GMAIL)
w.chain("New reply", "Config", "Parse reply", "Mark replied", "Interested?", "HubSpot contact", "Alert me")
w.save("02-reply-catcher.json")

# ── 03 follow-up ──────────────────────────────────────────────────────────
w = WF("Visa B2B 03 – Bengali follow-up after 4 days")
cron(w, "30 11 * * 0-4", [0, 0])
config(w, [220, 0])
read_sheet(w, [440, 0])
w.node("Pick due follow-ups", "n8n-nodes-base.code", {"jsCode": PICK_FOLLOWUP_JS}, [660, 0], 2)
w.chain("Schedule", "Config", "Read leads", "Pick due follow-ups")
gmail_send(w, "Send follow-up", [1100, 120])
update_sheet(w, "Mark followed up", ["followups", "followed_up_at"], [1320, 120])
paced_loop(w, "Pick due follow-ups", None, "Send follow-up", "Mark followed up", 880)
w.save("03-follow-up.json")

# ── 00 email finder ───────────────────────────────────────────────────────
FIND_JS = r"""const out = [];
for (const { json: l } of $input.all()) {
  if (l.status !== 'needs_email' || !l.website) continue;
  const base = 'https://' + String(l.website).replace(/^https?:\/\//, '').replace(/\/.*$/, '');
  out.push({ json: { ...l, pages: [base, base + '/contact', base + '/contact-us'] } });
}
return out.slice(0, 40);"""
PICK_EMAIL_JS = r"""const l = $('One at a time').item.json;
const domain = String(l.website).replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/\/.*$/, '');
const html = $input.all().map(i => String(i.json.data || '')).join(' ');
const found = [...new Set((html.match(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi) || []).map(e => e.toLowerCase()))]
  .filter(e => !/\.(png|jpe?g|gif|webp|svg)$/.test(e) && !/(sentry|wixpress|example|domain\.com)/.test(e));
const rank = e => (e.endsWith('@' + domain) ? 0 : 10) + (/^(visa|b2b|info|contact|sales|support)@/.test(e) ? 0 : 1);
found.sort((a, b) => rank(a) - rank(b));
return [{ json: { email: l.email, website: l.website, found_email: found[0] || '',
  status: found[0] ? 'new' : 'no_email_found', notes: (l.notes || '') + (found.length > 1 ? ' | also: ' + found.slice(1, 3).join(', ') : '') } }];"""
w = WF("Visa B2B 00 – Find emails from agency websites")
cron(w, "0 9 * * 0-4", [0, 0])
config(w, [220, 0])
read_sheet(w, [440, 0])
w.node("Rows needing email", "n8n-nodes-base.code", {"jsCode": FIND_JS}, [660, 0], 2)
w.chain("Schedule", "Config", "Read leads", "Rows needing email")
w.node("One at a time", "n8n-nodes-base.splitInBatches", {"batchSize": 1, "options": {}}, [880, 0], 3)
w.link("Rows needing email", "One at a time")
w.node("Split pages", "n8n-nodes-base.splitOut", {"fieldToSplitOut": "pages", "options": {}}, [1100, 120], 1)
w.node("Fetch page", "n8n-nodes-base.httpRequest", {"url": "={{ $json.pages }}", "options": {
    "timeout": 15000, "redirect": {"redirect": {"followRedirects": True}},
    "response": {"response": {"responseFormat": "text", "outputPropertyName": "data"}}}},
    [1320, 120], 4.2, onError="continueRegularOutput")
w.node("Pick best email", "n8n-nodes-base.code", {"jsCode": PICK_EMAIL_JS, "mode": "runOnceForAllItems"}, [1540, 120], 2)
w.node("Save email", "n8n-nodes-base.googleSheets", {
    "operation": "update",
    "documentId": {"__rl": True, "mode": "id", "value": "={{ $('Config').first().json.cfg.sheetId }}"},
    "sheetName": {"__rl": True, "mode": "name", "value": "={{ $('Config').first().json.cfg.sheetTab }}"},
    "columns": {"mappingMode": "defineBelow", "matchingColumns": ["website"],
                "value": {"website": "={{ $json.website }}", "email": "={{ $json.found_email }}",
                          "status": "={{ $json.status }}", "notes": "={{ $json.notes }}"}},
    "options": {}}, [1760, 120], 4.5, CRED_SHEETS)
w.link("One at a time", "Split pages", out=1)
w.chain("Split pages", "Fetch page", "Pick best email", "Save email")
w.link("Save email", "One at a time")
w.save("00-email-finder.json")

print("wrote", sorted(os.listdir(OUT)))
