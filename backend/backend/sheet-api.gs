/**
 * RoadGuard - Google Sheet "server"
 * Joins Google Form reports and app reports into one "Potholes" tab,
 * and serves that list to the RoadGuard app.
 *
 * SET UP (once):
 * 1. Open your form's RESPONSE spreadsheet.
 * 2. Extensions -> Apps Script. Delete any sample code, paste ALL of this file, click Save.
 * 3. Run the function "setup" once (choose it in the dropdown, click Run, allow permissions).
 *    It creates the "Potholes" tab and imports the form responses you already have.
 * 4. Deploy -> New deployment -> gear icon -> "Web app".
 *      Execute as: Me
 *      Who has access: Anyone
 *    Click Deploy, allow permissions, and COPY the "Web app URL" (ends in /exec).
 * 5. Send that URL to Claude (it goes into the app).
 *
 * Form responses are imported automatically each time the app loads the list.
 *
 * BIG DATASETS LATER: paste rows into the "Import" tab (created by setup).
 * Columns: lat | lng | severity | side | note | road
 *   severity = small, medium or deep ; side = left, centre, right or full
 * Rows are merged into "Potholes" the next time the app loads, then marked "done".
 * Tip: in Google Sheets, File -> Import -> Upload a CSV -> "Append to current sheet"
 * while the Import tab is open.
 */

const MERGE_M = 15;   // reports closer than this are the same pothole
const HEAD = ['id','lat','lng','severity','side','status','confirmations','first_seen','last_seen','source','road','note','photo','gone_votes','devices','gone_devices'];
const GONE_VOTES = 2;   // this many "gone / repaired" taps FROM DIFFERENT PHONES mark a pothole repaired (1 if it was reported only once)
/* Abuse protection. Each app sends a random code for its phone (no name, no account).
   - A phone counts once per pothole: it cannot confirm a pothole twice, or vote "gone" twice.
   - Jolts confirm a new pothole only when they come from 2 different phones.
   - Each phone may send at most PER_PHONE writes per 10 minutes, and all phones together ALL_PHONES.
   A determined attacker can still fake many phone codes; this stops casual spam and stops one rider
   creating or deleting potholes alone. A public launch would add sign-in. */
const PER_PHONE = 60, ALL_PHONES = 1000;
function cleanDev_(v){ const t = String(v || '').replace(/[^0-9a-f]/gi, '').slice(0, 24); return t || 'legacy'; }
function limited_(dev){
  const c = CacheService.getScriptCache(), slot = Math.floor(Date.now() / 600000);
  const k1 = 'w' + slot + dev, k2 = 'w' + slot + '*';
  const a = Number(c.get(k1) || 0) + 1, b = Number(c.get(k2) || 0) + 1;
  c.put(k1, String(a), 900); c.put(k2, String(b), 900);
  return a > PER_PHONE || b > ALL_PHONES;
}
const listOf_ = v => String(v || '').split(',').filter(Boolean);
function ensureCols_(sh){
  const head = sh.getRange(1, 1, 1, Math.max(sh.getLastColumn(), HEAD.length)).getValues()[0];
  HEAD.forEach((h, i) => { if(head[i] !== h) sh.getRange(1, i+1).setValue(h).setFontWeight('bold'); });
}

function setup(){
  ensureCols_(potholeSheet_());
  joltSheet_();
  importSheet_();
  syncForm_();
  syncImport_();
}

/* ---------- the app reads the list ---------- */
function doGet(e){
  syncForm_();
  syncImport_();
  const sh = potholeSheet_(), rows = sh.getDataRange().getValues().slice(1), now = Date.now();
  const list = rows.filter(r => r[1] !== '' && r[2] !== '' && r[5] !== 'repaired').map(r => ({
    id: String(r[0]), lat: Number(r[1]), lng: Number(r[2]),
    severity: r[3] || 'medium', side: r[4] || 'centre', status: r[5] || 'unconfirmed',
    confirmations: Number(r[6]) || 1,
    last_seen_hours: r[8] ? Math.max(0, (now - new Date(r[8]).getTime()) / 36e5) : 0,
    note: r[11] || ''
  }));
  return json_({ok:true, count:list.length, potholes:list});
}

/* ---------- the app's + button sends a pothole ---------- */
function doPost(e){
  try{
    const d = JSON.parse(e.postData.contents);
    const dev = cleanDev_(d.device);
    if(limited_(dev)) return json_({ok:false, error:'too many reports from this phone, try again in 10 minutes'});
    if(d.action === 'gone') return json_(markGone_(String(d.id || ''), Number(d.lat), Number(d.lng), dev));
    if(d.action === 'jolt') return json_(addJolt_(d, dev));
    const lat = Number(d.lat), lng = Number(d.lng);
    if(!isFinite(lat) || !isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return json_({ok:false, error:'bad location'});
    const sev = ['small','medium','deep'].indexOf(d.severity) >= 0 ? d.severity : 'medium';
    const side = ['left','centre','right','full'].indexOf(d.side) >= 0 ? d.side : 'centre';
    const note = String(d.note || '').slice(0, 500);
    const lock = LockService.getScriptLock(); lock.waitLock(20000);   // two phones reporting at once must not clash
    let id;
    try{ id = addOrMerge_({lat, lng, severity:sev, side, note, photo:String(d.photo || '').slice(0, 49000), source: note.indexOf('auto-detected') === 0 ? 'auto' : 'app', time:new Date(), device:dev}); }
    finally { lock.releaseLock(); }
    return json_({ok:true, id});
  }catch(err){ return json_({ok:false, error:String(err)}); }
}

/* ---------- import new Google Form responses ---------- */
function syncForm_(){
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try{
    const ss = SpreadsheetApp.getActiveSpreadsheet();
    const form = ss.getSheets().find(s => s.getLastRow() > 0 &&
      s.getRange(1,1,1,s.getLastColumn()).getValues()[0].some(h => String(h).toLowerCase().indexOf('google maps link') >= 0));
    if(!form) return;
    const data = form.getDataRange().getValues(), head = data[0].map(h => String(h).toLowerCase());
    const col = word => head.findIndex(h => h.indexOf(word) >= 0);
    const cLoc = col('google maps link'), cRoad = col('road name'), cSize = col('how big'), cDepth = col('how deep'),
          cSide = col('where is it on the road'), cNote = col('anything else'), cPhoto = col('photo'), cTime = Math.max(0, col('timestamp'));
    const props = PropertiesService.getScriptProperties();
    const done = Number(props.getProperty('formRowsDone') || 1);   // row 1 is the header
    const unread = [];
    for(let i = done; i < data.length; i++){
      const r = data[i], ll = parseLatLng_(String(r[cLoc] || ''));
      if(!ll){ unread.push(i+1); continue; }   // could not read a location: listed in the "Team review" note below
      const size = String(r[cSize] || '').toLowerCase(), depth = String(r[cDepth] || '').toLowerCase(), side = String(r[cSide] || '').toLowerCase();
      let severity = depth.indexOf('deep') >= 0 ? 'deep' : depth.indexOf('medium') >= 0 ? 'medium' : depth.indexOf('shallow') >= 0 ? 'small'
                   : size.indexOf('large') >= 0 ? 'deep' : size.indexOf('small') >= 0 ? 'small' : 'medium';
      let s = side.indexOf('left') >= 0 ? 'left' : side.indexOf('right') >= 0 ? 'right' : side.indexOf('full') >= 0 ? 'full' : 'centre';
      if(size.indexOf('broken') >= 0) s = 'full';
      addOrMerge_({lat:ll.lat, lng:ll.lng, severity, side:s, note:String(r[cNote] || ''), road:String(r[cRoad] || ''),
                   photo: cPhoto >= 0 ? String(r[cPhoto] || '') : '', source:'form', time: r[cTime] instanceof Date ? r[cTime] : new Date()});
    }
    props.setProperty('formRowsDone', String(data.length));
    if(unread.length) props.setProperty('formRowsUnread', (props.getProperty('formRowsUnread') ? props.getProperty('formRowsUnread') + ',' : '') + unread.join(','));
  } finally { lock.releaseLock(); }
}

/* Reads "18.5204, 73.8567", a full Google Maps link, or a short maps.app.goo.gl link (followed to the full link) */
function parseLatLng_(t){
  t = String(t || '').trim();
  const direct = coordsIn_(t);
  if(direct) return direct;
  const m = t.match(/https?:\/\/\S+/);
  if(!m) return null;
  let url = m[0];
  for(let hop = 0; hop < 4; hop++){            // short links redirect to the full Google Maps link
    let res;
    try{ res = UrlFetchApp.fetch(url, {followRedirects:false, muteHttpExceptions:true}); }catch(e){ return null; }
    const h = res.getHeaders(), next = h.Location || h.location;
    const found = coordsIn_(decodeURIComponent(next || '')) || (next ? null : coordsIn_(res.getContentText().slice(0, 200000)));
    if(found) return found;
    if(!next) return null;
    url = next;
  }
  return null;
}
function coordsIn_(t){
  const pats = [/!3d(-?\d{1,2}\.\d+)!4d(-?\d{1,3}\.\d+)/, /[?&](?:q|query|ll|destination)=(-?\d{1,2}\.\d+)\s*,\s*(-?\d{1,3}\.\d+)/,
                /@(-?\d{1,2}\.\d+),(-?\d{1,3}\.\d+)/, /(-?\d{1,2}\.\d{3,})\s*,\s*(-?\d{1,3}\.\d{3,})/];
  for(const re of pats){
    const m = t.match(re);
    if(m){ const lat = Number(m[1]), lng = Number(m[2]); if(Math.abs(lat) <= 90 && Math.abs(lng) <= 180 && !(lat === 0 && lng === 0)) return {lat, lng}; }
  }
  return null;
}

/* ---------- add a new pothole, or confirm an existing one nearby ---------- */
function addOrMerge_(p){
  const sh = potholeSheet_(), rows = sh.getDataRange().getValues();
  const rank = {small:1, medium:2, deep:3};
  for(let i = 1; i < rows.length; i++){
    const r = rows[i];
    if(r[1] === '' || r[5] === 'repaired') continue;
    if(dist_(p.lat, p.lng, Number(r[1]), Number(r[2])) <= MERGE_M){
      const devs = listOf_(r[14]);
      if(p.device && devs.indexOf(p.device) >= 0){   // this phone already reported or confirmed it: only note that it was seen again
        sh.getRange(i+1, 9, 1, 1).setValue(p.time);
        return String(r[0]);
      }
      if(p.device){ devs.push(p.device); sh.getRange(i+1, 15).setValue(devs.slice(-50).join(',')); }
      sh.getRange(i+1, 16).setValue('');   // a new phone saw it, so earlier "gone" votes no longer count
      const conf = (Number(r[6]) || 1) + 1;
      const sev = (rank[p.severity] || 2) > (rank[r[3]] || 2) ? p.severity : r[3];   // keep the worse severity
      sh.getRange(i+1, 4, 1, 1).setValue(sev);
      sh.getRange(i+1, 6, 1, 1).setValue(conf >= 2 ? 'confirmed' : 'unconfirmed');
      sh.getRange(i+1, 7, 1, 1).setValue(conf);
      sh.getRange(i+1, 9, 1, 1).setValue(p.time);
      sh.getRange(i+1, 14, 1, 1).setValue(0);   // seen again, so earlier "gone" taps no longer count
      return String(r[0]);
    }
  }
  const id = 'P' + (rows.length).toString().padStart(4,'0');
  sh.appendRow([id, p.lat, p.lng, p.severity || 'medium', p.side || 'centre', 'unconfirmed', 1, p.time, p.time,
                p.source || '', p.road || '', p.note || '', p.photo || '', 0, p.device || '', '']);
  return id;
}

/* ---------- a rider taps "Gone / repaired" ---------- */
function markGone_(id, lat, lng, dev){
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try{
    const sh = potholeSheet_(); ensureCols_(sh); const rows = sh.getDataRange().getValues();
    for(let i = 1; i < rows.length; i++){
      const r = rows[i];
      if(r[5] === 'repaired') continue;
      const same = id ? String(r[0]) === id : (isFinite(lat) && dist_(lat, lng, Number(r[1]), Number(r[2])) <= MERGE_M);
      if(!same) continue;
      const voters = listOf_(r[15]), need = (Number(r[6]) || 1) <= 1 ? 1 : GONE_VOTES;
      if(voters.indexOf(dev) >= 0) return {ok:true, id:String(r[0]), votes:voters.length, repaired:false, note:'this phone already voted'};
      voters.push(dev);
      const votes = voters.length;
      sh.getRange(i+1, 14).setValue(votes); sh.getRange(i+1, 16).setValue(voters.join(','));
      if(votes >= need){ sh.getRange(i+1, 6).setValue('repaired'); sh.getRange(i+1, 9).setValue(new Date()); }
      return {ok:true, id:String(r[0]), votes, repaired: votes >= need};
    }
    return {ok:true, id:'', note:'pothole not found (already repaired or not in this database)'};
  } finally { lock.releaseLock(); }
}

/* ---------- a rider's phone felt a jolt (auto-detect) ----------
   - Near a pothole already on the map: it counts as one more confirmation.
   - Otherwise it waits in the "Jolts" tab. When a jolt from a DIFFERENT ride lands within 15 m,
     the spot becomes a confirmed pothole for everyone. A single jolt alone never shows on the map,
     so one speed breaker or one bad landing does not create a false pothole. Jolts expire after 30 days. */
const JOLT_DAYS = 30;
function addJolt_(d, dev){
  const lat = Number(d.lat), lng = Number(d.lng);
  if(!isFinite(lat) || !isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return {ok:false, error:'bad location'};
  const sev = ['small','medium','deep'].indexOf(d.severity) >= 0 ? d.severity : 'medium';
  const ride = String(d.ride || ''), g = Number(d.g) || 0, now = new Date();
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try{
    const ps = potholeSheet_(); ensureCols_(ps); const prow = ps.getDataRange().getValues(), rank = {small:1, medium:2, deep:3};
    for(let i = 1; i < prow.length; i++){
      const r = prow[i];
      if(r[1] === '' || r[5] === 'repaired') continue;
      if(dist_(lat, lng, Number(r[1]), Number(r[2])) <= MERGE_M){
        const devs = listOf_(r[14]);
        ps.getRange(i+1, 9).setValue(now);
        if(devs.indexOf(dev) >= 0) return {ok:true, id:String(r[0]), confirmed:false, how:'this phone already counted here'};
        devs.push(dev); ps.getRange(i+1, 15).setValue(devs.slice(-50).join(','));
        const conf = (Number(r[6]) || 1) + 1;
        if((rank[sev] || 2) > (rank[r[3]] || 2)) ps.getRange(i+1, 4).setValue(sev);
        ps.getRange(i+1, 6).setValue('confirmed'); ps.getRange(i+1, 7).setValue(conf);
        ps.getRange(i+1, 14).setValue(0); ps.getRange(i+1, 16).setValue('');
        return {ok:true, id:String(r[0]), confirmed:true, how:'existing pothole'};
      }
    }
    const js = joltSheet_(), rows = js.getDataRange().getValues(), cutoff = now.getTime() - JOLT_DAYS*864e5;
    const match = [];
    for(let i = 1; i < rows.length; i++){
      const r = rows[i];
      if(r[6] || !(r[0] instanceof Date) || r[0].getTime() < cutoff) continue;
      const rDev = String(r[8] || 'ride:' + r[5]);   // older rows without a phone code count by ride
      if(rDev !== dev && String(r[5]) !== ride && dist_(lat, lng, Number(r[1]), Number(r[2])) <= MERGE_M) match.push(i);
    }
    js.appendRow([now, lat, lng, sev, g, ride, '', d.bump ? 'maybe speed breaker' : '', dev]);
    if(!match.length) return {ok:true, pending:true, note:'waiting for a second phone to feel this spot'};
    let worst = sev, sumLat = lat, sumLng = lng;
    match.forEach(i => { const r = rows[i]; if((rank[r[3]] || 2) > (rank[worst] || 2)) worst = r[3]; sumLat += Number(r[1]); sumLng += Number(r[2]); });
    const n = match.length + 1, id = 'P' + String(prow.length).padStart(4,'0');
    const phones = [...new Set(match.map(i => String(rows[i][8] || 'ride:' + rows[i][5])).concat([dev]))], k = phones.length;   // number of different phones
    ps.appendRow([id, sumLat/n, sumLng/n, worst, 'centre', 'confirmed', k, now, now, 'auto', '', `found by riders' phones (${n} jolts from ${k} different phones)`, '', 0, phones.filter(x => x.indexOf('ride:') !== 0).join(','), '']);
    match.forEach(i => js.getRange(i+1, 7).setValue(id));
    js.getRange(js.getLastRow(), 7).setValue(id);
    return {ok:true, id, confirmed:true, how:k + ' different phones felt this spot'};
  } finally { lock.releaseLock(); }
}
function joltSheet_(){
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName('Jolts');
  if(!sh){
    sh = ss.insertSheet('Jolts');
    sh.getRange(1,1,1,9).setValues([['time','lat','lng','size','jolt_g','ride','became_pothole','note','device']]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  if(sh.getRange(1, 9).getValue() !== 'device') sh.getRange(1, 9).setValue('device').setFontWeight('bold');
  return sh;
}

/* ---------- bulk import tab for big datasets ---------- */
function importSheet_(){
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName('Import');
  if(!sh){
    sh = ss.insertSheet('Import');
    sh.getRange(1,1,1,7).setValues([['lat','lng','severity','side','note','road','status (filled in automatically)']]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  return sh;
}
function syncImport_(){
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try{
    const sh = importSheet_(), rows = sh.getDataRange().getValues();
    for(let i = 1; i < rows.length; i++){
      const r = rows[i];
      if(String(r[6]).indexOf('done') === 0 || String(r[6]).indexOf('skipped') === 0) continue;
      const lat = Number(r[0]), lng = Number(r[1]);
      if(r[0] === '' || !isFinite(lat) || !isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180){
        if(r[0] !== '' || r[1] !== '') sh.getRange(i+1,7).setValue('skipped: bad location');
        continue;
      }
      const sev = String(r[2]).toLowerCase(), side = String(r[3]).toLowerCase().replace('center','centre');
      const id = addOrMerge_({lat, lng, severity:['small','medium','deep'].indexOf(sev) >= 0 ? sev : 'medium',
        side:['left','centre','right','full'].indexOf(side) >= 0 ? side : 'centre',
        note:String(r[4] || ''), road:String(r[5] || ''), source:'import', time:new Date()});
      sh.getRange(i+1,7).setValue('done: ' + id);
    }
  } finally { lock.releaseLock(); }
}

function potholeSheet_(){
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName('Potholes');
  if(!sh){
    sh = ss.insertSheet('Potholes');
    sh.getRange(1,1,1,HEAD.length).setValues([HEAD]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  if(!colsChecked_){ ensureCols_(sh); colsChecked_ = true; }
  return sh;
}
let colsChecked_ = false;

function dist_(a1, o1, a2, o2){
  const R = 6371000, toR = Math.PI/180;
  const x = (o2-o1)*toR*Math.cos((a1+a2)/2*toR), y = (a2-a1)*toR;
  return Math.sqrt(x*x + y*y) * R;
}

function json_(obj){
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
