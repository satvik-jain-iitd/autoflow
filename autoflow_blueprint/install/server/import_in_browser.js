// import_in_browser.js - imports install/server/bundle.json into the n8n server.
//
// Why it runs in the browser: the n8n connector (MCP) has no tool to create a folder and it
// takes workflows only as SDK code. This script uses the same calls the n8n editor itself makes
// (checked against the n8n 2.34.6 source), from a tab where the owner is signed in.
//
// It only ADDS things: tags, folders, workflows. It never changes, activates, moves or deletes
// anything that already exists. It is safe to run twice: what exists is skipped.
//
// Steps (each is one call from the agent, in an n8n tab):
//   1. paste this file            -> defines window.af
//   2. await af.setup()           -> tags and folders, returns their ids
//   3. upload bundle.json to the hidden file input #af-bundle (the agent's file-upload tool)
//   4. await af.importAll(0, 11); await af.importAll(11, 21)   -> creates the workflows
//   5. await af.verify()          -> one line per workflow: name, folder, active, tags
(() => {
  const PROJECT = 'IW9uQ1V084WZWfb2';
  const TAGS = ['🏭 AutoFlow', 'CORE', 'SAL-1', 'MAIN', 'SUB', 'ALT'];
  // key, name, parent key (null = project root). Order matters: a parent comes first.
  const FOLDERS = [
    ['autoflow', 'AutoFlow', null],
    ['core', 'Core', 'autoflow'],
    ['marketing', 'Marketing', 'autoflow'],
    ['sales', 'Sales', 'autoflow'],
    ['support', 'Support', 'autoflow'],
    ['finance', 'Finance', 'autoflow'],
    ['operations', 'Operations', 'autoflow'],
    ['sal1', 'SAL1 Enquiry Desk', 'sales'],
    ['sal1_alt', 'ALT intake', 'sal1'],
  ];
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const api = async (method, path, body) => {
    const r = await fetch('/rest' + path, {
      method,
      headers: { 'browser-id': localStorage.getItem('n8n-browserId') || '', accept: 'application/json', 'content-type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await r.text();
    if (!r.ok) throw new Error(method + ' ' + path + ' -> ' + r.status + ' ' + text.slice(0, 300));
    const j = text ? JSON.parse(text) : {};
    return j && typeof j === 'object' && 'data' in j ? j.data : j;
  };
  const af = (window.af = window.af || { tags: {}, folders: {}, created: [], skipped: [], errors: [] });

  af.setup = async () => {
    const haveTags = await api('GET', '/tags');
    for (const t of haveTags) af.tags[t.name] = t.id;
    const newTags = [];
    for (const name of TAGS) if (!af.tags[name]) { const t = await api('POST', '/tags', { name }); af.tags[name] = t.id; newTags.push(name); }
    const have = await api('GET', '/projects/' + PROJECT + '/folders?take=200');
    const find = (name, parentId) => have.find((f) => f.name === name && ((f.parentFolder && f.parentFolder.id) || f.parentFolderId || null) === parentId);
    const newFolders = [];
    for (const [key, name, parentKey] of FOLDERS) {
      const parentId = parentKey ? af.folders[parentKey] : null;
      const ex = find(name, parentId);
      if (ex) { af.folders[key] = ex.id; continue; }
      const f = await api('POST', '/projects/' + PROJECT + '/folders', parentId ? { name, parentFolderId: parentId } : { name });
      af.folders[key] = f.id; newFolders.push(name); have.push({ id: f.id, name, parentFolderId: parentId });
      await sleep(150);
    }
    if (!document.getElementById('af-bundle')) {
      const i = document.createElement('input'); i.type = 'file'; i.id = 'af-bundle'; i.accept = '.json';
      i.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:99999;opacity:0.01;width:40px;height:20px';
      document.body.appendChild(i);
    }
    return { newTags, newFolders, folders: af.folders };
  };

  af.importAll = async (from, to) => {
    const input = document.getElementById('af-bundle');
    if (!input || !input.files || !input.files[0]) throw new Error('bundle.json is not in the file input yet');
    if (!af.bundle) af.bundle = JSON.parse(await input.files[0].text());
    const out = [];
    for (const wf of af.bundle.slice(from, to)) {
      try {
        if (!af.folders[wf._folder]) throw new Error('no folder id for ' + wf._folder + ' (run af.setup first)');
        const exists = await api('GET', '/workflows/' + wf.id + '/exists');
        if (exists === true || (exists && exists.exists)) { af.skipped.push(wf.name); out.push('skip   ' + wf.name); continue; }
        const body = { id: wf.id, name: wf.name, description: wf.description, nodes: wf.nodes, connections: wf.connections,
          settings: wf.settings, meta: wf.meta, pinData: {}, projectId: PROJECT, parentFolderId: af.folders[wf._folder],
          tags: wf._tags.map((t) => af.tags[t]).filter(Boolean) };
        const res = await api('POST', '/workflows', body);
        if (res.id !== wf.id) throw new Error('server gave id ' + res.id + ' instead of ' + wf.id);
        af.created.push(wf.name); out.push('create ' + wf.name + (res.active ? '  ACTIVE?!' : ''));
      } catch (e) { af.errors.push(wf.name + ': ' + e.message); out.push('ERROR  ' + wf.name + ': ' + String(e.message).slice(0, 200)); break; }
      await sleep(350);
    }
    return out;
  };

  af.verify = async () => {
    const ids = (af.bundle || []).map((w) => w.id);
    const q = new URLSearchParams({ take: '100', // the list is paged; for more than 100 workflows on the server, page with skip
      select: JSON.stringify(['id', 'name', 'active', 'parentFolder', 'tags', 'description', 'updatedAt']) }); // updatedAt is needed: without it n8n 2.34.6 answers 500
    const all = await api('GET', '/workflows?' + q.toString());
    const mine = all.filter((w) => ids.includes(w.id));
    return { expected: ids.length, found: mine.length, active: mine.filter((w) => w.active).length,
      noDescription: mine.filter((w) => !w.description).length,
      rows: mine.map((w) => w.name + ' | ' + (w.parentFolder ? w.parentFolder.name : 'ROOT') + ' | ' + (w.tags || []).map((t) => t.name).join(',')) };
  };
  return 'af ready';
})();
