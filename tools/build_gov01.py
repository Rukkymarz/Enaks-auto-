#!/usr/bin/env python3
"""Generates workflows/gov-01-nightly-grant-bid-finder.json (run: python tools/build_gov01.py).

Nightly: searches Grants.gov (no key) and SAM.gov (credential "SAM.gov API key") for both
businesses, drops anything seen before, AI-scores fit with FreeLLMAPI, emails ONE digest and
waits for the owner to pick which ones to draft. Picked items get a draft pursuit package by
email. Nothing is ever submitted, applied for or sent to a buyer or funder.
"""
import json, uuid, os

def nid(): return str(uuid.uuid4())
N, C = [], {}
def node(name, typ, ver, pos, params, creds=None, extra=None):
    n = {"id": nid(), "name": name, "type": typ, "typeVersion": ver, "position": pos, "parameters": params}
    if creds: n["credentials"] = creds
    if extra: n.update(extra)
    N.append(n); return name
def link(a, b, kind="main", out=0):
    C.setdefault(a, {}).setdefault(kind, [])
    while len(C[a][kind]) <= out: C[a][kind].append([])
    C[a][kind][out].append({"node": b, "type": kind, "index": 0})

PROFILES = {
 "ENAKS": "Enaks Auto and Transportation, a for-profit small business in North Metro Atlanta, Georgia "
  "(Gwinnett, Fulton, DeKalb). Services: non-emergency medical transportation, medical courier and local "
  "delivery (prescriptions, lab specimens, supplies), airport/corporate/group transportation, towing and "
  "roadside, mobile mechanics and fleet maintenance, local hauling. NAICS 485991, 492210, 485320, 488410, "
  "811111, 484110, 485999. No certifications, contract awards or past performance on record yet. "
  "Grant interests: community and senior mobility, healthcare access, fleet uptime, local jobs.",
 "ECC": "Express Cleaning Consult, a for-profit small business based in Georgia that books vetted partner "
  "cleaners. Services: commercial janitorial, recurring facility, office and warehouse cleaning, "
  "post-construction cleanup, deep cleaning, disinfection, move-in/out and turnover cleaning. NAICS 561720 "
  "(primary). Priority markets: Georgia, Michigan, New York, Philadelphia, Chicago. No certifications, "
  "contract awards or past performance on record yet. Grant interests: workforce training, local hiring, "
  "job creation, small business growth.",
}
SEARCHES = (
  [{"business": "ENAKS", "source": "grants", "q": q} for q in
   ["transportation", "mobility", "medical transportation", "workforce"]] +
  [{"business": "ECC", "source": "grants", "q": q} for q in
   ["workforce training", "small business", "women-owned"]] +
  [{"business": "ENAKS", "source": "sam", "q": c} for c in ["485991", "492210", "485320", "488410", "811111", "484110", "485999"]] +
  [{"business": "ECC", "source": "sam", "q": c} for c in ["561720", "561790"]]
)

node("README", "n8n-nodes-base.stickyNote", 1, [-400, -260], {"width": 520, "height": 300, "content":
 "## GOV-01 Nightly grant & bid finder (Enaks + Express)\n"
 "2:17 AM ET daily. Grants.gov (no key) + SAM.gov (credential **SAM.gov API key**; branch skips quietly without it).\n"
 "New items only -> FreeLLMAPI fit score -> top 8 in ONE email to the owner.\n"
 "You reply in the email form with the numbers to draft (e.g. `1,3`). Picked items get a draft pursuit package by email.\n"
 "**Nothing is ever submitted, applied for, or sent to a buyer or funder. You submit in the portal yourself.**"})
node("Nightly 2:17am", "n8n-nodes-base.scheduleTrigger", 1.2, [-400, 100], {"rule": {"interval": [{"field": "cronExpression", "expression": "17 2 * * *"}]}})
node("Run now", "n8n-nodes-base.manualTrigger", 1, [-400, 280], {})
node("Search list", "n8n-nodes-base.code", 2, [-160, 180], {"jsCode":
 "const profiles = " + json.dumps(PROFILES) + ";\nconst searches = " + json.dumps(SEARCHES) + ";\n"
 "return searches.map(s => ({ json: { ...s, profile: profiles[s.business] } }));"})
link("Nightly 2:17am", "Search list"); link("Run now", "Search list")
node("Grant or contract?", "n8n-nodes-base.if", 2.2, [60, 180], {"conditions": {"options": {"caseSensitive": True, "typeValidation": "loose", "version": 2}, "combinator": "and",
 "conditions": [{"id": nid(), "leftValue": "={{ $json.source }}", "rightValue": "grants", "operator": {"type": "string", "operation": "equals"}}]}, "options": {}})
link("Search list", "Grant or contract?")
node("Grants.gov search", "n8n-nodes-base.httpRequest", 4.2, [300, 60], {"method": "POST", "url": "https://api.grants.gov/v1/api/search2",
 "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify({ keyword: $json.q, oppStatuses: 'forecasted|posted', eligibilities: '23|99', rows: 25 }) }}", "options": {}},
 extra={"onError": "continueRegularOutput"})
node("SAM.gov search", "n8n-nodes-base.httpRequest", 4.2, [300, 300], {"url": "=https://api.sam.gov/opportunities/v2/search", "authentication": "genericCredentialType", "genericAuthType": "httpQueryAuth",
 "sendQuery": True, "queryParameters": {"parameters": [{"name": "ncode", "value": "={{ $json.q }}"},
  {"name": "postedFrom", "value": "={{ $now.minus({days: 2}).toFormat('MM/dd/yyyy') }}"}, {"name": "postedTo", "value": "={{ $now.toFormat('MM/dd/yyyy') }}"},
  {"name": "ptype", "value": "o,k,p,r"}, {"name": "limit", "value": "50"}]}, "options": {}},
 creds={"httpQueryAuth": {"name": "SAM.gov API key"}}, extra={"onError": "continueRegularOutput"})
link("Grant or contract?", "Grants.gov search", out=0); link("Grant or contract?", "SAM.gov search", out=1)
node("Normalize grants", "n8n-nodes-base.code", 2, [520, 60], {"mode": "runOnceForEachItem", "jsCode":
 "const s = $('Grant or contract?').item.json;\nconst hits = (($json.data || $json).oppHits) || [];\n"
 "return { json: { rows: hits.map(h => ({ key: 'G-' + h.id, kind: 'Grant', business: s.business, profile: s.profile, title: h.title,\n"
 "  ref: h.number, buyer: h.agencyName || h.agency || h.agencyCode, deadline: h.closeDate || 'see listing', place: 'see listing',\n"
 "  setaside: '', url: 'https://www.grants.gov/search-results-detail/' + h.id })) } };"})
node("Normalize contracts", "n8n-nodes-base.code", 2, [520, 300], {"mode": "runOnceForEachItem", "jsCode":
 "const s = $('Grant or contract?').item.json;\nconst ops = ($json.opportunitiesData || []).filter(o => o.active !== 'No');\n"
 "return { json: { rows: ops.map(o => ({ key: 'C-' + o.noticeId, kind: 'Contract', business: s.business, profile: s.profile, title: o.title,\n"
 "  ref: o.solicitationNumber || o.noticeId, buyer: o.fullParentPathName || o.department, deadline: o.responseDeadLine || 'see listing',\n"
 "  place: ((o.placeOfPerformance || {}).state || {}).code || 'see listing', setaside: o.typeOfSetAsideDescription || '', url: o.uiLink })) } };"})
link("Grants.gov search", "Normalize grants"); link("SAM.gov search", "Normalize contracts")
node("All results", "n8n-nodes-base.merge", 3, [740, 180], {})
link("Normalize grants", "All results"); C["Normalize contracts"] = {"main": [[{"node": "All results", "type": "main", "index": 1}]]}
node("New only", "n8n-nodes-base.code", 2, [960, 180], {"jsCode":
 "// Remembers keys between nightly runs (static data persists for the activated workflow).\n"
 "const mem = $getWorkflowStaticData('global'); mem.seen = mem.seen || {};\nconst out = []; const now = Date.now();\n"
 "for (const it of $input.all()) for (const r of (it.json.rows || [])) {\n"
 "  if (!r.key || mem.seen[r.key]) continue; mem.seen[r.key] = now; out.push({ json: r });\n}\n"
 "for (const k of Object.keys(mem.seen)) if (now - mem.seen[k] > 120 * 864e5) delete mem.seen[k];\n"
 "// fair share: up to 20 per business per night\n"
 "const per = {}; return out.filter(o => (per[o.json.business] = (per[o.json.business] || 0) + 1) <= 20);"})
link("All results", "New only")
node("Score fit", "@n8n/n8n-nodes-langchain.informationExtractor", 1.2, [1180, 180], {
 "text": "={{ 'Business: ' + $json.profile + '\\n\\nOpportunity (' + $json.kind + '): ' + $json.title + '\\nBuyer/funder: ' + $json.buyer + '\\nRef: ' + $json.ref + '\\nDeadline: ' + $json.deadline + '\\nPlace: ' + $json.place + '\\nSet-aside: ' + $json.setaside }}",
 "attributes": {"attributes": [
  {"name": "score", "type": "number", "description": "Fit 0-100: service match, a for-profit small business is eligible, location workable, deadline realistic. 0 if the business is clearly ineligible (e.g. grant only for states, tribes, nonprofits or universities).", "required": True},
  {"name": "why", "description": "One sentence: why it fits or not", "required": True},
  {"name": "gap", "description": "The biggest eligibility or evidence gap, one short phrase", "required": True}]},
 "options": {"systemPromptTemplate": "You screen government contracts and grants for a small business. Be strict about eligibility. Never assume certifications, past performance or registrations the profile does not state."}})
node("AI model (FreeLLMAPI)", "@n8n/n8n-nodes-langchain.lmChatOpenAi", 1.2, [1180, 400], {"model": {"__rl": True, "mode": "id", "value": "auto"}, "options": {"temperature": 0.1}},
 creds={"openAiApi": {"name": "OpenAI account"}})
link("New only", "Score fit"); link("AI model (FreeLLMAPI)", "Score fit", kind="ai_languageModel")
node("Keep good fits", "n8n-nodes-base.code", 2, [1400, 180], {"jsCode":
 "const rows = $input.all().map((it, i) => ({ ...$('New only').all()[i].json, ...(it.json.output || it.json) }))\n"
 "  .filter(r => Number(r.score) >= 60).sort((a, b) => b.score - a.score).slice(0, 8)\n  .map((r, i) => ({ ...r, n: i + 1 }));\n"
 "return rows.length ? [{ json: { rows } }] : [];"})
link("Score fit", "Keep good fits")
DIGEST = ("={{ '<h2>' + $json.rows.length + ' new grant/contract fits</h2><p>Nothing has been applied for or submitted. Pick the numbers you want drafted in the form below.</p><ol>' + "
 "$json.rows.map(r => '<li><b>[' + r.business + ' &middot; ' + r.kind + '] ' + r.title + '</b><br>' + r.buyer + ' &middot; ref ' + r.ref + ' &middot; due ' + r.deadline + ' &middot; ' + r.place + (r.setaside ? ' &middot; ' + r.setaside : '') + "
 "'<br>Fit ' + r.score + ': ' + r.why + '<br>Gap: ' + r.gap + '<br><a href=\"' + r.url + '\">Open listing</a></li>').join('') + '</ol>' }}")
node("Email digest + wait for picks", "n8n-nodes-base.emailSend", 2.1, [1620, 180], {"operation": "sendAndWait",
 "fromEmail": "Grant & Bid Finder <alerts@expresscleaningconsult.com>", "toEmail": "expressconsulting92@gmail.com",
 "subject": "={{ $json.rows.length + ' new grant/contract fits (' + $now.toFormat('MMM d') + ') — pick what to draft' }}",
 "message": DIGEST, "responseType": "customForm",
 "formFields": {"values": [{"fieldLabel": "Numbers to draft (e.g. 1,3) or none", "fieldType": "text", "requiredField": True},
  {"fieldLabel": "Notes for the drafts", "fieldType": "textarea"}]},
 "options": {"limitWaitTime": {"values": {"limitType": "afterTimeInterval", "resumeAmount": 3, "resumeUnit": "days"}}}},
 creds={"smtp": {"name": "Social email (SMTP)"}})
link("Keep good fits", "Email digest + wait for picks")
node("Picked items", "n8n-nodes-base.code", 2, [1840, 180], {"jsCode":
 "const d = $json.data || {};\nconst raw = String(d['Numbers to draft (e.g. 1,3) or none'] || '');\n"
 "const picks = (raw.match(/\\d+/g) || []).map(Number);\nconst rows = $('Keep good fits').first().json.rows;\n"
 "return rows.filter(r => picks.includes(r.n)).map(r => ({ json: { ...r, notes: d['Notes for the drafts'] || '' } }));"})
link("Email digest + wait for picks", "Picked items")
node("Draft pursuit package", "@n8n/n8n-nodes-langchain.chainLlm", 1.5, [2060, 180], {"promptType": "define",
 "text": "={{ 'Prepare a DRAFT pursuit package for the owner to review. It will not be submitted by you.\\n\\nBusiness: ' + $json.profile + '\\n\\n' + $json.kind + ': ' + $json.title + '\\nBuyer/funder: ' + $json.buyer + '\\nRef: ' + $json.ref + '\\nDeadline: ' + $json.deadline + '\\nListing: ' + $json.url + '\\nKnown gap: ' + $json.gap + '\\nOwner notes: ' + $json.notes + '\\n\\nWrite in plain text with these headings: 1) Go / no-go and why, 2) Eligibility and registration checklist (SAM/UEI, certifications, insurance, licenses), 3) What the solicitation or program likely requires (say to verify in the listing), 4) Draft narrative or capability response (200-300 words, only facts from the business profile; put [CONFIRM] where a fact is needed), 5) Questions for the owner, 6) Next steps with dates before the deadline.' }}"})
node("AI model for drafts", "@n8n/n8n-nodes-langchain.lmChatOpenAi", 1.2, [2060, 400], {"model": {"__rl": True, "mode": "id", "value": "auto"}, "options": {"temperature": 0.3}},
 creds={"openAiApi": {"name": "OpenAI account"}})
link("Picked items", "Draft pursuit package"); link("AI model for drafts", "Draft pursuit package", kind="ai_languageModel")
node("Email draft for review", "n8n-nodes-base.emailSend", 2.1, [2280, 180], {"fromEmail": "Grant & Bid Finder <alerts@expresscleaningconsult.com>", "toEmail": "expressconsulting92@gmail.com",
 "subject": "={{ 'DRAFT for review — ' + $('Picked items').item.json.business + ': ' + $('Picked items').item.json.title.slice(0, 70) }}", "emailFormat": "text",
 "text": "={{ 'NOT SUBMITTED. Review, edit, then submit yourself in the portal.\\nListing: ' + $('Picked items').item.json.url + '\\nDeadline: ' + $('Picked items').item.json.deadline + '\\n\\n' + $json.text }}", "options": {}},
 creds={"smtp": {"name": "Social email (SMTP)"}})
link("Draft pursuit package", "Email draft for review")

wf = {"name": "GOV-01 Nightly grant & bid finder (review first)", "nodes": N, "connections": C, "active": False,
      "settings": {"executionOrder": "v1", "timezone": "America/New_York", "saveManualExecutions": True}}
out = os.path.join(os.path.dirname(__file__), "..", "workflows", "gov-01-nightly-grant-bid-finder.json")
json.dump(wf, open(out, "w", encoding="utf-8"), indent=1)
print("wrote", os.path.normpath(out), len(N), "nodes")
