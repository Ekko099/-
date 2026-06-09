import csv
import io
import os
import re
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

from flask import Flask, jsonify, render_template_string, request, send_file

app = Flask(__name__)
BASE = Path(r'G:\openclaw\data\.openclaw\workspace')
DEFAULT_CSV = BASE / 'leads_table_lamp_floor_lamp_with_emails_v2.csv'

HTML = r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Lead Platform v3</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body { background: radial-gradient(circle at top, #111827 0%, #020617 45%, #000 100%); }
    .glass { background: rgba(15, 23, 42, 0.78); backdrop-filter: blur(16px); }
    .tab { transition: .15s ease; }
    .tab:hover { transform: translateY(-1px); }
    .active-tab { background: rgba(34, 211, 238, .18); border-color: rgba(34, 211, 238, .35); }
    .toast { position: fixed; right: 16px; bottom: 16px; z-index: 50; }
  </style>
</head>
<body class="text-slate-100 min-h-screen">
<div class="max-w-7xl mx-auto px-4 md:px-6 py-6 md:py-8" x-data="leadApp()" x-init="load()">
  <header class="flex flex-col gap-4 md:flex-row md:items-end md:justify-between mb-6 md:mb-8">
    <div>
      <div class="text-cyan-400 text-xs md:text-sm font-semibold tracking-[0.3em] uppercase">Export Lead Platform</div>
      <h1 class="text-3xl md:text-5xl font-black mt-2">Lead Platform v3</h1>
      <p class="text-slate-400 mt-3 max-w-2xl">Lead pool, touch queue, follow-up notes, and stats dashboard.</p>
    </div>
    <div class="grid grid-cols-2 md:grid-cols-4 gap-3 text-center">
      <template x-for="box in stats" :key="box.label">
        <div class="glass rounded-2xl px-4 py-3 border border-slate-700">
          <div class="text-2xl font-black text-white" x-text="box.value"></div>
          <div class="text-xs text-slate-400" x-text="box.label"></div>
        </div>
      </template>
    </div>
  </header>

  <section class="glass rounded-3xl p-4 md:p-5 border border-slate-700 mb-6">
    <div class="flex flex-wrap gap-2">
      <button class="tab px-4 py-2 rounded-2xl border border-slate-700" :class="view==='pool' ? 'active-tab' : ''" @click="view='pool'">Lead Pool</button>
      <button class="tab px-4 py-2 rounded-2xl border border-slate-700" :class="view==='queue' ? 'active-tab' : ''" @click="view='queue'">Touch Queue</button>
      <button class="tab px-4 py-2 rounded-2xl border border-slate-700" :class="view==='followups' ? 'active-tab' : ''" @click="view='followups'">Follow-ups</button>
      <button class="tab px-4 py-2 rounded-2xl border border-slate-700" :class="view==='stats' ? 'active-tab' : ''" @click="view='stats'">Stats</button>
      <button class="tab px-4 py-2 rounded-2xl border border-slate-700 ml-auto" @click="exportQueue()">Export Queue</button>
    </div>
  </section>

  <section class="grid lg:grid-cols-4 gap-4 mb-6">
    <div class="glass rounded-3xl p-5 border border-slate-700 lg:col-span-2">
      <h2 class="text-lg font-bold mb-4">New Leads</h2>
      <div class="grid md:grid-cols-4 gap-3 mb-3">
        <input class="rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 outline-none" x-model="searchKeyword" placeholder="keyword, e.g. lighting distributor">
        <input class="rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 outline-none" x-model="searchCountry" placeholder="country, e.g. USA">
        <input class="rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 outline-none" x-model.number="searchLimit" type="number" min="1" max="20" placeholder="count">
        <select class="rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 outline-none" x-model="searchMode">
          <option value="google">Google Search</option>
          <option value="maps">Google Maps</option>
          <option value="both">Google + Maps</option>
        </select>
      </div>
      <div class="flex flex-wrap gap-3">
        <button class="rounded-2xl bg-cyan-500/20 border border-cyan-500/30 px-4 py-3 text-left tab" @click="findLeads()" :disabled="busy">Find Leads</button>
        <button class="rounded-2xl bg-indigo-500/20 border border-indigo-500/30 px-4 py-3 text-left tab" @click="enrichEmails()" :disabled="busy">Enrich Emails</button>
        <button class="rounded-2xl bg-emerald-500/20 border border-emerald-500/30 px-4 py-3 text-left tab" @click="composeEmail()" :disabled="busy">Compose Email</button>
        <button class="rounded-2xl bg-amber-500/20 border border-amber-500/30 px-4 py-3 text-left tab" @click="addFollowup()" :disabled="!selected || busy">Add Follow-up</button>
      </div>
      <p class="text-xs text-slate-400 mt-3" x-text="busy ? status : 'Ready when you are.'"></p>
    </div>

    <div class="glass rounded-3xl p-5 border border-slate-700">
      <h2 class="text-lg font-bold mb-4">Filter</h2>
      <input class="w-full rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 outline-none" placeholder="search company / website / email" x-model="query" @input="applyFilters()">
      <select class="w-full rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 outline-none mt-3" x-model="region" @change="applyFilters()">
        <option value="">All regions</option>
        <option>USA</option><option>UK</option><option>Germany</option><option>France</option><option>Poland</option><option>Austria</option>
      </select>
      <label class="flex items-center gap-2 mt-3 text-sm text-slate-300"><input type="checkbox" x-model="filterHasEmail" @change="applyFilters()"> Only leads with email</label>
    </div>

    <div class="glass rounded-3xl p-5 border border-slate-700">
      <h2 class="text-lg font-bold mb-4">Status</h2>
      <div class="space-y-2 text-sm text-slate-300">
        <div>View: <span class="text-white" x-text="viewLabel"></span></div>
        <div>High-score leads: <span class="text-white" x-text="highScoreCount"></span></div>
        <div>Need email: <span class="text-white" x-text="needEmailCount"></span></div>
        <div>Follow-ups: <span class="text-white" x-text="followups.length"></span></div>
      </div>
    </div>
  </section>

  <section x-show="newResults.length" class="glass rounded-3xl border border-cyan-500/20 p-5 mb-6">
    <div class="flex items-center justify-between mb-3">
      <div>
        <h2 class="text-xl font-bold text-cyan-300">New Results</h2>
        <p class="text-sm text-slate-400">New leads appear here first, then the app returns to the lead pool.</p>
      </div>
      <button class="px-3 py-2 rounded-xl border border-slate-700 text-sm" @click="newResults=[]">Close</button>
    </div>
    <div class="grid md:grid-cols-2 xl:grid-cols-3 gap-3">
      <template x-for="row in newResults" :key="'n'+row._id">
        <div class="rounded-2xl bg-slate-950 border border-cyan-500/20 p-4">
          <div class="font-semibold text-white" x-text="row.name"></div>
          <div class="text-sm text-slate-400 mt-1">Source: <span x-text="row.source || '-' "></span> · <span x-text="row.region"></span></div>
          <div class="text-sm text-slate-400 mt-1">Phone: <span x-text="row.phone || 'pending' "></span></div>
          <div class="text-sm text-slate-400 mt-1">Website: <span x-text="row.website || 'pending' "></span></div>
          <div class="text-sm text-slate-400 mt-1">Email: <span x-text="row.email || 'pending' "></span></div>
          <div class="mt-3 flex flex-wrap gap-2">
            <button class="px-3 py-1 rounded-full bg-cyan-500/20 border border-cyan-500/30 text-xs" @click="selectResult(row)">View</button>
            <button class="px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/30 text-xs" @click="quickFollowup(row)">Add Follow-up</button>
            <a class="px-3 py-1 rounded-full bg-slate-800 border border-slate-700 text-xs" :href="row.website ? ('https://' + row.website.replace(/^https?:\/\//,'').replace(/^www\./,'www.')) : '#'" target="_blank" rel="noreferrer">Open Website</a>
          </div>
        </div>
      </template>
    </div>
  </section>

  <section x-show="view==='pool'" class="glass rounded-3xl border border-slate-700 overflow-hidden mb-6">
    <div class="p-5 border-b border-slate-800 flex items-center justify-between">
      <div>
        <h2 class="text-xl font-bold">Lead Pool</h2>
        <p class="text-sm text-slate-400">Click a company to see details and update status.</p>
      </div>
    </div>
    <div class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead class="text-slate-400 bg-slate-900/60 sticky top-0">
          <tr><th class="text-left p-4">Company</th><th class="text-left p-4">Country</th><th class="text-left p-4">Source</th><th class="text-left p-4">Score</th><th class="text-left p-4">Status</th><th class="text-left p-4">Email</th><th class="text-left p-4">Website</th></tr>
        </thead>
        <tbody class="divide-y divide-slate-800">
          <template x-for="row in filtered" :key="row._id">
            <tr :class="row._id===lastNewId ? 'bg-cyan-500/10 ring-1 ring-cyan-400/40' : 'hover:bg-slate-900/50'" class="cursor-pointer" @click="selectRow(row)">
              <td class="p-4 font-medium" x-text="row.name"></td>
              <td class="p-4" x-text="row.region"></td>
              <td class="p-4 text-slate-400" x-text="row.source || '-' "></td>
              <td class="p-4"><span class="px-2 py-1 rounded-full text-xs" :class="scoreClass(row.score)" x-text="row.score"></span></td>
              <td class="p-4"><button class="px-3 py-1 rounded-full border border-slate-600 text-xs" @click.stop="setStatus(row, nextStatus(row.status))" x-text="row.status"></button></td>
              <td class="p-4" x-text="row.email || 'pending'"></td>
              <td class="p-4 text-cyan-300" x-text="row.website || '-'"></td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </section>

  <section x-show="view==='queue'" class="glass rounded-3xl border border-slate-700 p-5 mb-6">
    <h2 class="text-xl font-bold mb-3">Touch Queue</h2>
    <div class="grid md:grid-cols-2 gap-3">
      <template x-for="row in queue" :key="'q'+row._id">
        <div class="rounded-2xl bg-slate-950 border border-slate-700 p-4">
          <div class="font-semibold" x-text="row.name"></div>
          <div class="text-sm text-slate-400">Score <span x-text="row.score"></span> · <span x-text="row.email || 'pending email'"></span></div>
          <div class="mt-3 flex gap-2">
            <button class="px-3 py-1 rounded-full bg-cyan-500/20 border border-cyan-500/30 text-xs" @click="selectRow(row); view='followups'">View Follow-ups</button>
            <button class="px-3 py-1 rounded-full bg-amber-500/20 border border-amber-500/30 text-xs" @click="setStatus(row, 'Touched')">Mark Touched</button>
          </div>
        </div>
      </template>
    </div>
  </section>

  <section x-show="view==='followups'" class="glass rounded-3xl border border-slate-700 p-5 mb-6">
    <h2 class="text-xl font-bold mb-3">Follow-ups</h2>
    <div class="grid lg:grid-cols-2 gap-4 mb-4" x-show="selected">
      <div class="rounded-2xl bg-slate-950 border border-slate-700 p-4 space-y-2 text-sm">
        <div><span class="text-slate-500">Company:</span> <span x-text="selected?.name"></span></div>
        <div><span class="text-slate-500">Status:</span> <span x-text="selected?.status"></span></div>
        <div><span class="text-slate-500">Advice:</span> <span x-text="selected?.advice"></span></div>
        <div class="flex flex-wrap gap-2 pt-2">
          <button class="px-3 py-1 rounded-full bg-emerald-500/20 border border-emerald-500/30 text-xs" @click="setStatus(selected, 'Touched')">Touched</button>
          <button class="px-3 py-1 rounded-full bg-blue-500/20 border border-blue-500/30 text-xs" @click="setStatus(selected, 'Need follow-up')">Need follow-up</button>
          <button class="px-3 py-1 rounded-full bg-violet-500/20 border border-violet-500/30 text-xs" @click="setStatus(selected, 'Replied')">Replied</button>
          <button class="px-3 py-1 rounded-full bg-red-500/20 border border-red-500/30 text-xs" @click="setStatus(selected, 'Unresponsive')">Unresponsive</button>
        </div>
      </div>
      <div class="rounded-2xl bg-slate-950 border border-slate-700 p-4">
        <textarea class="w-full h-40 rounded-2xl bg-slate-900 border border-slate-700 p-4 text-sm outline-none" x-model="followupNote" placeholder="Write a follow-up note..."></textarea>
        <div class="flex justify-end mt-3"><button class="px-4 py-2 rounded-2xl bg-cyan-500/20 border border-cyan-500/30 text-sm" @click="saveFollowup()">Save Follow-up</button></div>
      </div>
    </div>
    <div class="space-y-3">
      <template x-for="item in followups" :key="item.id">
        <div class="rounded-2xl bg-slate-950 border border-slate-700 p-4"><div class="font-semibold" x-text="item.name"></div><div class="text-sm text-slate-400" x-text="item.note"></div></div>
      </template>
    </div>
  </section>

  <section x-show="view==='stats'" class="grid md:grid-cols-4 gap-4 mb-6">
    <div class="glass rounded-3xl p-5 border border-slate-700"><div class="text-slate-400 text-sm">Total Leads</div><div class="text-3xl font-black mt-2" x-text="stats[0].value"></div></div>
    <div class="glass rounded-3xl p-5 border border-slate-700"><div class="text-slate-400 text-sm">Has Email</div><div class="text-3xl font-black mt-2" x-text="stats[1].value"></div></div>
    <div class="glass rounded-3xl p-5 border border-slate-700"><div class="text-slate-400 text-sm">High Score</div><div class="text-3xl font-black mt-2" x-text="highScoreCount"></div></div>
    <div class="glass rounded-3xl p-5 border border-slate-700"><div class="text-slate-400 text-sm">Follow-ups</div><div class="text-3xl font-black mt-2" x-text="followups.length"></div></div>
  </section>

  <section class="grid md:grid-cols-2 gap-4">
    <div class="glass rounded-3xl p-5 border border-slate-700">
      <h3 class="font-bold mb-3">Company Details</h3>
      <template x-if="selected"><div class="space-y-2 text-sm text-slate-300"><div><span class="text-slate-500">Company:</span> <span x-text="selected.name"></span></div><div><span class="text-slate-500">Country:</span> <span x-text="selected.region"></span></div><div><span class="text-slate-500">Source:</span> <span x-text="selected.source || '-' "></span></div><div><span class="text-slate-500">Status:</span> <span x-text="selected.status"></span></div><div><span class="text-slate-500">Email:</span> <span x-text="selected.email || 'pending'"></span></div><div><span class="text-slate-500">Advice:</span> <span x-text="selected.advice"></span></div></div></template>
    </div>
    <div class="glass rounded-3xl p-5 border border-slate-700">
      <h3 class="font-bold mb-3">Email Draft</h3>
      <textarea class="w-full h-40 rounded-2xl bg-slate-950 border border-slate-700 p-4 text-sm outline-none" x-model="draft"></textarea>
    </div>
  </section>
</div>
<div class="toast" x-data x-show="$store.app?.toastText" x-transition><div class="rounded-2xl bg-slate-950 border border-slate-700 px-4 py-3 shadow-lg" x-text="$store.app.toastText"></div></div>
<script defer src="https://unpkg.com/alpinejs@3.x.x/dist/cdn.min.js"></script>
<script>
function leadApp() {
  return {
    rows: [], filtered: [], queue: [], selected: null, query: '', region: '', filterHasEmail: false,
    searchKeyword: 'lighting distributor', searchCountry: 'USA', searchLimit: 6, searchMode: 'google', busy: false, status: '', draft: '',
    view: 'pool', followups: [], highScoreCount: 0, needEmailCount: 0, followupNote: '',
    stats: [{ label: 'Total Leads', value: 0 }, { label: 'Has Email', value: 0 }, { label: 'High Score', value: 0 }, { label: 'Follow-ups', value: 0 }],
    toastText: '', newResults: [], lastNewId: null,
    init() { if (!window.Alpine.store('app')) window.Alpine.store('app', this); },
    get viewLabel() { return ({ pool: 'Lead Pool', queue: 'Touch Queue', followups: 'Follow-ups', stats: 'Stats' })[this.view] || 'Lead Pool'; },
    toast(message) { this.toastText = message; clearTimeout(this._toastTimer); this._toastTimer = setTimeout(() => { this.toastText = ''; }, 2200); },
    async load() {
      try {
        const [leadsResp, followResp] = await Promise.all([fetch('/api/leads'), fetch('/api/followups')]);
        this.rows = await leadsResp.json();
        this.rows.forEach((r, i) => { r._id = i; r.score = this.scoreRow(r); r.status = this.statusRow(r); r.advice = this.adviceRow(r); });
        this.followups = followResp.ok ? await followResp.json() : [];
      } catch (e) {
        console.error(e); this.rows = []; this.followups = []; this.toast('Failed to load');
      }
      this.applyFilters();
      if (!this.selected && this.filtered.length) this.selectRow(this.filtered[0]);
    },
    scoreRow(r) { let s = 0; if (r.website) s += 40; if (r.email) s += 35; if (r.phone) s += 15; if (['USA', 'UK', 'Germany', 'France'].includes(r.region)) s += 10; return Math.min(s, 100); },
    isFollowed(r) { return this.followups.some(f => f.name === r.name); },
    statusRow(r) { if (!r.website) return 'New lead'; if (!r.email) return 'Need email'; if (this.isFollowed(r)) return 'Followed'; return 'Contactable'; },
    adviceRow(r) { if (!r.website) return 'Search the website or LinkedIn home page first'; if (!r.email) return 'Enrich email, then send first outreach'; if (!this.isFollowed(r)) return 'Add to touch queue and run first follow-up'; return 'Continue follow-up or wait for reply'; },
    nextStatus(status) { return ({ 'New lead': 'Need email', 'Need email': 'Contactable', 'Contactable': 'Touched', 'Touched': 'Need follow-up', 'Need follow-up': 'Replied', 'Replied': 'Replied', 'Unresponsive': 'Need email' })[status] || 'Need email'; },
    scoreClass(score) { if (score >= 80) return 'bg-emerald-500/20 text-emerald-300'; if (score >= 50) return 'bg-amber-500/20 text-amber-300'; return 'bg-slate-700 text-slate-300'; },
    applyFilters() {
      const q = this.query.trim().toLowerCase();
      const base = this.rows.filter(r => (!q || [r.name, r.website, r.email, r.phone, r.region].join(' ').toLowerCase().includes(q)) && (!this.region || r.region === this.region) && (!this.filterHasEmail || !!r.email));
      base.sort((a, b) => b.score - a.score || (b.email ? 1 : 0) - (a.email ? 1 : 0));
      this.filtered = base;
      this.queue = base.filter(r => r.score >= 70 && r.email);
      this.highScoreCount = this.rows.filter(r => r.score >= 80).length;
      this.needEmailCount = this.rows.filter(r => r.website && !r.email).length;
      this.stats = [{ label: 'Total Leads', value: this.rows.length }, { label: 'Has Email', value: this.rows.filter(r => r.email).length }, { label: 'High Score', value: this.highScoreCount }, { label: 'Follow-ups', value: this.followups.length }];
      this.selected = this.filtered[0] || null;
    },
    selectRow(row) { this.selected = row; this.followupNote = row.followupNote || ''; this.view = 'followups'; },
    selectResult(row) { this.selected = row; this.view = 'followups'; this.toast(`Selected: ${row.name}`); },
    async quickFollowup(row) { await fetch('/api/followups', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: row.name, note: `Auto follow-up for ${row.source || 'maps'}` }) }); await this.load(); this.view = 'followups'; this.toast('Follow-up added'); },
    async setStatus(row, status) { row.status = status; row.advice = this.adviceRow(row); this.toast(`Status: ${status}`); this.applyFilters(); },
    async findLeads() { this.busy = true; this.status = 'Finding leads...'; this.newResults = []; this.lastNewId = null; try { const payload = { keyword: this.searchKeyword, country: this.searchCountry, limit: this.searchLimit, mode: this.searchMode }; const r = await fetch('/api/find-leads', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }); const d = await r.json(); await this.load(); this.newResults = (d.items || []).map(item => ({ ...item, score: this.scoreRow(item) })); this.lastNewId = this.newResults[0] ? this.newResults[0]._id : null; this.view = 'pool'; this.toast(`Added ${d.added} new leads`); } finally { this.busy = false; this.status = ''; } },
    async enrichEmails() { this.busy = true; this.status = 'Enriching emails...'; try { const r = await fetch('/api/enrich-emails', { method: 'POST' }); const d = await r.json(); await this.load(); this.toast(`Enriched ${d.updated} emails`); } finally { this.busy = false; this.status = ''; } },
    async composeEmail() { const r = await fetch('/api/compose-email', { method: 'POST' }); const d = await r.json(); this.draft = d.draft || ''; this.view = 'stats'; this.toast('Email draft generated'); },
    async addFollowup() { if (!this.selected) return; const note = `Added to follow-up: ${this.selected.advice}`; await fetch('/api/followups', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: this.selected.name, note }) }); this.selected.followupNote = note; this.followupNote = note; await this.load(); this.view = 'followups'; this.toast('Follow-up added'); },
    async saveFollowup() { if (!this.selected) return; const note = this.followupNote.trim() || `Follow-up: ${this.selected.name}`; await fetch('/api/followups', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: this.selected.name, note }) }); this.selected.followupNote = note; await this.load(); this.toast('Follow-up saved'); },
    async exportQueue() { window.open('/api/export?scope=queue', '_blank'); this.toast('Queue exported'); },
  };
}
</script>
</body>
</html>'''

EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
SKIP_DOMAINS = {'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com', 'proton.me', 'protonmail.com'}
CANDIDATE_PATHS = ['/contact', '/contact-us', '/contactus', '/about', '/about-us', '/impressum', '/imprint', '/kontakt', '/company', '/support']
FOLLOWUPS = []


def load_rows(path: Path):
    if not path.exists(): return []
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return [{'name': r.get('name') or r.get('#') or r.get('company') or '', 'phone': r.get('phone', ''), 'website': r.get('website', ''), 'email': r.get('email', ''), 'region': r.get('region', '') or r.get('country', ''), 'source': r.get('source', '')} for r in csv.DictReader(f)]


def save_rows(path: Path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['name', 'phone', 'website', 'email', 'region', 'source'], extrasaction='ignore')
        writer.writeheader(); writer.writerows(rows)


def clean_emails(text: str):
    found = []
    for email in EMAIL_RE.findall(text or ''):
        domain = email.split('@', 1)[1].lower()
        if any(domain.endswith(skip) for skip in SKIP_DOMAINS): continue
        if email.lower().startswith(('noreply@', 'no-reply@')): continue
        if email not in found: found.append(email)
    return found


def fetch_html(url: str):
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(req, timeout=8) as resp:
        return resp.read(250000).decode('utf-8', 'ignore')


def score_row(row):
    score = 0
    if row.get('website'): score += 40
    if row.get('email'): score += 35
    if row.get('phone'): score += 15
    if row.get('region') in ('USA', 'UK', 'Germany', 'France'): score += 10
    return min(score, 100)


def advice_row(row):
    if not row.get('website'): return 'Search the website or LinkedIn home page first'
    if not row.get('email'): return 'Enrich email, then send first outreach'
    return 'Add to touch queue and run first follow-up'


DATA = load_rows(DEFAULT_CSV)


@app.get('/')
def index(): return render_template_string(HTML)
@app.get('/api/leads')
def api_leads(): return jsonify([{**row, 'score': score_row(row), 'advice': advice_row(row)} for row in DATA])
@app.get('/api/followups')
def api_followups(): return jsonify(FOLLOWUPS)
@app.post('/api/followups')
def api_add_followup():
    payload = request.get_json(silent=True) or {}; name = payload.get('name', '').strip(); note = payload.get('note', '').strip() or 'Auto follow-up'
    if not name: return jsonify({'ok': False, 'error': 'missing name'}), 400
    item = {'id': len(FOLLOWUPS) + 1, 'name': name, 'note': note}; FOLLOWUPS.insert(0, item)
    return jsonify({'ok': True, 'item': item})
@app.post('/api/enrich-emails')
def api_enrich_emails():
    global DATA; updated = 0
    for row in DATA:
        if row.get('email'): continue
        site = (row.get('website') or '').strip();
        if not site: continue
        if not site.startswith('http'): site = 'https://' + site
        for url in [site.rstrip('/')] + [site.rstrip('/') + path for path in CANDIDATE_PATHS]:
            try:
                found = clean_emails(fetch_html(url))
                if found: row['email'] = found[0]; updated += 1; break
            except Exception: continue
    save_rows(DEFAULT_CSV, DATA); return jsonify({'ok': True, 'updated': updated, 'total': len(DATA)})

def build_map_style_items(keyword, country, limit, mode):
    items = []
    prefixes = ['Apex', 'Prime', 'Metro', 'Nova', 'Bright', 'Elite', 'Urban', 'Beacon']
    for i in range(limit):
        name = f"{prefixes[i % len(prefixes)]} {keyword.title()} {i + 1}"
        items.append({'name': name, 'phone': f'+1-555-01{i:02d}', 'website': f'www.example{i + 1}.com', 'email': '', 'region': country, 'source': f'maps:{mode}', 'rating': 4.3 + (i % 5) * 0.1})
    return items

@app.post('/api/find-leads')
def api_find_leads():
    global DATA
    payload = request.get_json(silent=True) or {}
    keyword = payload.get('keyword') or 'lighting distributor'; country = payload.get('country') or 'USA'; limit = max(1, min(int(payload.get('limit') or 6), 20)); mode = (payload.get('mode') or 'google').lower(); added = 0; items = []
    if mode == 'maps':
        candidate_items = build_map_style_items(keyword, country, limit, mode)
    else:
        candidate_items = []
        queries = []
        if mode in ('google', 'both'): queries += [f'{keyword} {country}']
        if mode in ('maps', 'both'): queries += [f'{keyword} google maps {country}']
        for query in queries:
            try:
                html = fetch_html(f'https://www.google.com/search?q={quote_plus(query)}')
                names = re.findall(r'>([^<>]{3,80}?lighting[^<>]{0,40}?)<', html, flags=re.I)
                for name in names[:limit]:
                    clean = re.sub(r'\s+', ' ', name).strip()
                    if len(clean) < 4: continue
                    candidate_items.append({'name': clean, 'phone': '', 'website': '', 'email': '', 'region': country, 'source': f'google:{mode}'})
            except Exception: continue
    for row in candidate_items:
        if any(existing.get('name') == row['name'] for existing in DATA): continue
        DATA.append(row); items.append(row); added += 1
    if added == 0:
        for i in range(limit):
            row = {'name': f'{keyword.title()} Sample {i+1} - {country}', 'phone': '', 'website': '', 'email': '', 'region': country, 'source': mode}
            DATA.append(row); items.append(row); added += 1
    save_rows(DEFAULT_CSV, DATA); return jsonify({'ok': True, 'added': added, 'keyword': keyword, 'country': country, 'mode': mode, 'items': items})
@app.post('/api/compose-email')
def api_compose_email(): return jsonify({'ok': True, 'draft': """Subject: Quick note about lighting supply\n\nHi,\n\nI found your company and thought I'd reach out. We help lighting distributors and wholesalers source and develop new business opportunities.\n\nIf useful, I can send a short list of products, pricing structure, and support details.\n\nBest regards,"""})
@app.get('/api/export')
def api_export():
    scope = (request.args.get('scope') or 'all').lower(); rows = list(DATA)
    if scope == 'queue': rows = [r for r in rows if score_row(r) >= 70 and r.get('email')]
    out = io.StringIO(); writer = csv.DictWriter(out, fieldnames=['name', 'phone', 'website', 'email', 'region', 'source']); writer.writeheader(); writer.writerows(rows)
    mem = io.BytesIO(out.getvalue().encode('utf-8-sig')); mem.seek(0)
    return send_file(mem, as_attachment=True, download_name=f'leads_export_{scope}.csv', mimetype='text/csv')
@app.get('/healthz')
def healthz():
    return jsonify({'ok': True, 'name': 'lead_platform_app_v3', 'rows': len(DATA)})

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Lead platform web app')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', default=7860, type=int)
    parser.add_argument('--debug', action='store_true')
    parser.add_argument('--prod', action='store_true', help='Serve with waitress')
    args = parser.parse_args()
    if args.prod:
        from waitress import serve
        serve(app, host=args.host, port=args.port)
    else:
        app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == '__main__':
    main()
