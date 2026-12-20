// Minimal fake of the Google Apps Script services, enough to run the backend logic.
const fs = require('fs');
function makeSheet(name, rows){ return { name, rows,
  getDataRange(){ const self=this; return { getValues: () => self.rows.map(r => r.slice()) }; },
  getLastRow(){ return this.rows.length; }, getLastColumn(){ return Math.max(0, ...this.rows.map(r => r.length)); },
  getRange(r, c, nr=1, nc=1){ const self=this; return {
    getValues(){ const out=[]; for(let i=0;i<nr;i++){ const row=self.rows[r-1+i]||[]; out.push(Array.from({length:nc},(_,j)=> row[c-1+j] ?? '')); } return out; },
    getValue(){ return (self.rows[r-1]||[])[c-1] ?? ''; },
    setValue(v){ while(self.rows.length < r) self.rows.push([]); const row=self.rows[r-1]; while(row.length < c) row.push(''); row[c-1]=v; return this; },
    setValues(vs){ vs.forEach((vr,i)=>vr.forEach((v,j)=>this.setValueAt(r+i,c+j,v))); return this; },
    setValueAt(rr,cc,v){ while(self.rows.length < rr) self.rows.push([]); const row=self.rows[rr-1]; while(row.length < cc) row.push(''); row[cc-1]=v; },
    setFontWeight(){ return this; } }; },
  appendRow(r){ this.rows.push(r.slice()); }, setFrozenRows(){} }; }
const sheets = {};
global.SpreadsheetApp = { getActiveSpreadsheet: () => ({ getSheets: () => Object.values(sheets), getSheetByName: n => sheets[n] || null, insertSheet: n => (sheets[n] = makeSheet(n, [])) }) };
global.LockService = { getScriptLock: () => ({ waitLock(){}, releaseLock(){} }) };
const cache = {}; global.CacheService = { getScriptCache: () => ({ get: k => cache[k] ?? null, put: (k,v) => { cache[k]=v; } }) };
global.PropertiesService = { getScriptProperties: () => ({ getProperty: () => null, setProperty(){} }) };
global.ContentService = { MimeType:{JSON:1}, createTextOutput: t => ({ setMimeType(){ return t; } }) };
global.UrlFetchApp = { fetch(){ throw new Error('no net'); } };
eval(fs.readFileSync(process.argv[2], 'utf8') + '\nglobal.doPost=doPost; global.doGet=doGet; global.setup=setup;');
// an OLD sheet with 14 columns and one existing pothole, like the live one
sheets.Potholes = makeSheet('Potholes', [['id','lat','lng','severity','side','status','confirmations','first_seen','last_seen','source','road','note','photo','gone_votes'],
  ['P0001', 19.3206, 74.1693, 'medium', 'full', 'unconfirmed', 1, new Date(), new Date(), 'form', '', '', '', 0]]);
const post = b => JSON.parse(doPost({postData:{contents:JSON.stringify(b)}}));
const A='aaaa1111', B='bbbb2222', C='cccc3333', out=[];
const log = (t, r) => out.push(t.padEnd(52) + JSON.stringify(r));
log('A reports new pothole at sea', post({lat:10.3, lng:70.3, severity:'deep', side:'centre', note:'t', device:A}));
log('A reports the SAME spot again (must not confirm)', post({lat:10.30001, lng:70.3, severity:'deep', side:'centre', note:'t', device:A}));
log('B reports same spot (confirms: 2 phones)', post({lat:10.30002, lng:70.3, severity:'medium', side:'centre', note:'t', device:B}));
log('A votes gone', post({action:'gone', id:'P0002', device:A}));
log('A votes gone AGAIN (must not count)', post({action:'gone', id:'P0002', device:A}));
log('C votes gone (2 phones -> repaired)', post({action:'gone', id:'P0002', device:C}));
log('jolt: A ride1', post({action:'jolt', lat:10.4, lng:70.4, severity:'medium', g:1.2, ride:'r1', device:A}));
log('jolt: A ride2, same spot (same phone: must wait)', post({action:'jolt', lat:10.40002, lng:70.4, severity:'deep', g:1.9, ride:'r2', device:A}));
log('jolt: B ride3, same spot (2 phones -> pothole)', post({action:'jolt', lat:10.40001, lng:70.4, severity:'small', g:0.8, ride:'r3', device:B}));
log('jolt: B again at that pothole (already counted)', post({action:'jolt', lat:10.40001, lng:70.4, severity:'small', g:0.8, ride:'r4', device:B}));
log('old app, no phone code: report', post({lat:10.5, lng:70.5, severity:'medium', side:'left', note:'x'}));
log('old app, no phone code: report again', post({lat:10.5, lng:70.5, severity:'medium', side:'left', note:'x'}));
let blocked = 0; for(let i=0;i<70;i++){ const r = post({action:'gone', id:'NOPE', device:'dddd4444'}); if(!r.ok) blocked++; }
log('phone D sends 70 writes in 10 min: blocked', blocked);
const list = JSON.parse(doGet({})).potholes.map(p => `${p.id}:${p.status}:${p.confirmations}`);
log('map now shows', list);
console.log(out.join('\n'));
console.log('\nPotholes sheet header:', sheets.Potholes.rows[0].join(' | '));
console.log('Jolts sheet header   :', sheets.Jolts.rows[0].join(' | '));
