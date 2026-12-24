#!/usr/bin/env node
// Proves target_guard.js refuses a cookie workflow on the datacenter target and allows it on the laptop.
'use strict';
const { classify, deployAllowed, checkRegistry } = require('./target_guard');
let failed = 0;
const ok = (n, c, x) => { console.log(`${c ? 'ok  ' : 'FAIL'} ${n}${x ? '  ' + x : ''}`); if (!c) failed++; };

const targets = {
  laptop: { url: 'http://localhost:5678', class: 'home', allow_session: true },
  oracle: { url: 'https://n8n.example.com', class: 'datacenter', allow_session: false },
};
const cookieWf = { name: 'LI SUB 40 Gateway Call', nodes: [
  { name: 'Call gateway', type: 'n8n-nodes-base.httpRequest', parameters: { url: 'http://li-gateway:8080/profile', headerParameters: { parameters: [{ name: 'Cookie', value: 'li_at={{ $json.c }}' }] } } },
] };
const linkedinWf = { name: 'X', nodes: [{ name: 'Fetch', type: 'n8n-nodes-base.httpRequest', parameters: { url: 'https://www.linkedin.com/voyager/api/me' } }] };
const safeWf = { name: 'LI SUB 20 Parse Profile', nodes: [
  { name: 'Parse', type: 'n8n-nodes-base.code', parameters: { jsCode: 'return items.map(i => ({ json: { slug: i.json.url.split("/in/")[1] } }))' } },
  { name: 'Tell me', type: 'n8n-nodes-base.httpRequest', parameters: { url: 'https://api.telegram.org/bot/sendMessage' } },
] };
const taggedWf = { name: 'Y', tags: [{ name: 'session-bound' }], nodes: [] };

ok('cookie header -> session-bound', classify(cookieWf).session_bound);
ok('linkedin host -> session-bound', classify(linkedinWf).session_bound);
ok('tag -> session-bound', classify(taggedWf).session_bound);
ok('parser + telegram -> NOT session-bound', !classify(safeWf).session_bound, JSON.stringify(classify(safeWf).reasons));
ok('cookie wf REFUSED on oracle', !deployAllowed(cookieWf, 'oracle', targets).ok);
ok('cookie wf allowed on laptop', deployAllowed(cookieWf, 'laptop', targets).ok);
ok('safe wf allowed on oracle', deployAllowed(safeWf, 'oracle', targets).ok);
ok('unknown target refused', !deployAllowed(safeWf, 'cloud', targets).ok);
ok('laptop target with public url refused', !deployAllowed(cookieWf, 'laptop', { laptop: { url: 'https://n8n.public.com', class: 'home', allow_session: true } }).ok);
ok('sub call to session-bound SUB -> session-bound', classify(
  { name: 'MAIN', nodes: [{ name: 'Run gateway', type: 'n8n-nodes-base.executeWorkflow', parameters: { workflowId: { value: 'abc' } } }] },
  { registry: [{ id: 'abc', name: 'LI SUB 40', session_bound: true }] }).session_bound);
ok('registry: session-bound on oracle flagged', checkRegistry([{ name: 'A', target: 'oracle', session_bound: true }]).length === 1);
ok('registry: clean passes', checkRegistry([{ name: 'A', target: 'oracle' }, { name: 'B', target: 'laptop', session_bound: true }]).length === 0);

// ---- official app steps (owner decision, 24 Dec 2026): allowed on every target
const one = (type, parameters = {}, more = {}) => ({ name: 'T', nodes: [{ name: 'S', type, parameters, ...more }] });
const free = (n, wf, o) => ok('official: ' + n + ' allowed on oracle', deployAllowed(wf, 'oracle', targets, o).ok, JSON.stringify(classify(wf, o).reasons));
const held = (n, wf, o) => ok('still held: ' + n + ' refused on oracle', !deployAllowed(wf, 'oracle', targets, o).ok && deployAllowed(wf, 'laptop', targets, o).ok, JSON.stringify(classify(wf, o).reasons));
free('WhatsApp', one('n8n-nodes-base.whatsApp', { textBody: 'See https://www.facebook.com/ourshop' }, { credentials: { whatsAppApi: { id: '1', name: 'WhatsApp' } } }));
free('WhatsApp start step', one('n8n-nodes-base.whatsAppTrigger', { updates: ['messages'] }));
free('Facebook Graph', one('n8n-nodes-base.facebookGraphApi', { hostUrl: 'https://graph.facebook.com', node: '1/media' }));
free('Facebook Lead Ads', one('n8n-nodes-base.facebookLeadAdsTrigger', { page: 'https://www.facebook.com/ourshop' }));
free('LinkedIn', one('n8n-nodes-base.linkedIn', { text: 'New post https://www.linkedin.com/company/x' }));
free('X', one('n8n-nodes-base.twitter', { text: 'https://x.com/us/status/1' }));
free('Reddit', one('n8n-nodes-base.reddit', { url: 'https://www.reddit.com/r/n8n' }));
free('an app step used as an AI tool', one('n8n-nodes-base.linkedInTool', { text: 'https://www.linkedin.com/in/x' }));
free('a Telegram message with a LinkedIn link in it', one('n8n-nodes-base.telegram', { text: 'New lead: https://www.linkedin.com/in/x' }));
free('a note with a link to a help page of such a site', one('n8n-nodes-base.stickyNote', { content: '[Set up WhatsApp](https://developers.facebook.com/documentation/x)' }));
const kept = 'https://www.linkedin.com/feed'; const cookie = { name: 'Cookie', value: 'li_at=abc' };
held('HTTP Request to such a site', one('n8n-nodes-base.httpRequest', { url: kept }));
held('HTTP Request to x.com itself', one('n8n-nodes-base.httpRequest', { url: 'https://x.com/home' }));
held('HTTP Request as an AI tool', one('n8n-nodes-base.httpRequestTool', { url: kept }));
held('the AI kind of HTTP tool', one('@n8n/n8n-nodes-langchain.toolHttpRequest', { url: kept }));
held('Code that calls such a site', one('n8n-nodes-base.code', { jsCode: "await fetch('" + kept + "')" }));
held('such an address in the settings', one('n8n-nodes-base.set', { a: kept }));
held('Execute Command', one('n8n-nodes-base.executeCommand', { command: 'ls' }));
held('SSH', one('n8n-nodes-base.ssh', { command: 'ls' }));
held('a community step for such a site', one('n8n-nodes-linkedin-pro.linkedInPro'));
held('a community step under a scope', one('@someone/n8n-nodes-instagram-private.instagram'));
held('a community browser step', one('n8n-nodes-playwright.playwright'));
held('a built-in step that drives a browser elsewhere, on such a site', one('n8n-nodes-base.airtop', { url: kept }));
held('a built-in step that runs with your login elsewhere, on such a site', one('n8n-nodes-base.phantombuster', { url: kept }));
held('an official step that carries a cookie', one('n8n-nodes-base.facebookGraphApi', { headers: [cookie] }));
held('a cookie beside an official step', { name: 'T', nodes: [one('n8n-nodes-base.linkedIn').nodes[0], { name: 'Go', type: 'n8n-nodes-base.httpRequest', parameters: { url: 'https://our.own.box/x', headerParameters: { parameters: [cookie] } } }] });
held('a browser profile in the credential name of an official step', one('n8n-nodes-base.reddit', {}, { credentials: { redditOAuth2Api: { id: '1', name: 'browser profile 2' } } }));
held('an official step in a workflow marked laptop-only', { ...one('n8n-nodes-base.linkedIn'), meta: { target: 'laptop-only' } });
held('a note that says it holds a session token', one('n8n-nodes-base.stickyNote', { content: 'Uses li_at from the browser' }));
held('a step that only looks official', one('n8n-nodes-base-evil.linkedIn'));
held('a session-bound helper called beside an official step', { name: 'T', nodes: [one('n8n-nodes-base.linkedIn').nodes[0], { name: 'Run', type: 'n8n-nodes-base.executeWorkflow', parameters: { workflowId: { value: 'abc' } } }] }, { registry: [{ id: 'abc', name: 'G', session_bound: true }] });

console.log(failed ? `\n${failed} FAILED` : '\nall target-guard tests green');
process.exit(failed ? 1 : 0);
