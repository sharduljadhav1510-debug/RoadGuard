<p align="center"><img src="docs/logo.svg" width="120" alt="RoadGuard logo"></p>

# RoadGuard

**Know the pothole before you hit it.** Early pothole warnings for two-wheeler riders, and a live pothole map that riders build together.

RoadGuard warns a rider by vibration and voice before they reach a pothole or a broken stretch of road, on city streets and village roads alike. Every report a rider makes, and every pothole their phone feels while riding, goes into one shared map that all riders see within a minute.

- **Live app:** [https://super-chebakia-d435dd.netlify.app](https://super-chebakia-d435dd.netlify.app)  
  <img src="docs/RoadGuard_QR.png" width="180" alt="QR code that opens the RoadGuard app">
- **Theme:** Protecting Two-Wheeler Riders & Pedestrians (Indian Road Safety Hackathon)

| Map with pothole groups | Pothole card | Auto-detect review | Area setup |
|---|---|---|---|
| ![Map](docs/screenshots/map-groups.png) | ![Card](docs/screenshots/pothole-card.png) | ![Auto-detect](docs/screenshots/auto-detect-review.png) | ![Setup](docs/screenshots/area-setup.png) |

*Screenshots were taken on a test screen with a placeholder street drawing; the live app shows the real map.*

---

## 1. Theme and problem

**Theme:** Protecting Two-Wheeler Riders & Pedestrians.

**Problem.** Potholes and broken road stretches kill and injure two-wheeler riders in India every year: 2,385 deaths were officially recorded from potholes in 2024 (MoRTH), against 2,140 in 2019. Official counts are known to be low, because many crashes are recorded under other causes. A two-wheeler has no margin: a rider who sees a pothole late either hits it, losing balance, or swerves into traffic. Both happen most at night, in rain (when water hides the hole), and on unfamiliar or rural roads.

What riders lack is **early warning**. Existing apps let people report road problems, but they show them on a map that a rider cannot look at while riding, and they need an internet connection that village roads often do not have.

**Who it is for:** two-wheeler riders (commuters, delivery riders, students) on city and rural roads; secondarily, city corporations who need a live list of potholes.

## 2. Solution overview

RoadGuard is an installable web app (works from a link, "Add to Home screen", no Play Store needed).

**While riding** (phone on a handlebar mount, screen on):
- **Vibration first**, then voice: three long buzzes for a deep pothole, two for medium, one for small, plus a short reminder buzz 40 m before.
- Warns **at least 7 seconds ahead**: about 100 m in town, about 140 m at 72 km/h, up to 220 m (more in Night/Rain mode).
- **Two potholes close together are announced in one sentence**; **4 or more within 200 m** become one "Bad road ahead, go slowly" warning.
- **Vibration every time, voice not too often:** every pothole gets its buzz, but the voice speaks at most once every 15 seconds, so back-to-back potholes do not become a stream of talking. **A deep pothole always gets its voice warning.**
- **No panic braking:** the voice says "Slow down" when the pothole is far, and "Brake now" only within 60 m.
- Voice in English or Hindi, in a calm or a short, firm style (e.g. *"Brake now. Deep pothole in the centre, 80 metres."* or *"भाई, धीरे! आगे 80 मीटर पर गहरा गड्ढा है।"*), using the best natural voice on the phone.

**Choose a destination, like Google Maps:**
- Search a place and tap **Directions**: RoadGuard shows up to 3 routes with time, distance and **how many potholes each has** (deep, medium), tagged **Fastest** and **Fewest potholes**.
- On a chosen route, warnings follow the road: only potholes **on your route** (within 10 m of the road line) count, measured **along the road**, so there are no false warnings before a turn. A green banner shows the next turn and the time left; it says "You have arrived" at the end, and finds a new route if you go off it. Spoken turn-by-turn directions open in Google Maps with one tap.
- **Simulate this route** plays the ride for a demo.

**Building the map together:**
- **Auto-detect with crowd confirmation:** the phone's motion sensor feels the jolt of a pothole and records it, with a rough size from the jolt strength. After the ride the jolts are shared automatically. **One jolt alone never appears on the map**; when **2 different rides** feel the same spot (within 15 m), it becomes a confirmed pothole for everyone, and a jolt at a pothole already on the map counts as one more confirmation. (Riders who prefer can switch off "Share jolts automatically" and review the list by hand.)
- **+ button / long-press** to report a pothole with size, position on the road, photo and note; a **Google Form** for people without the app.
- **"Still here"** confirms a pothole; **"Gone / repaired"** votes remove it for everyone.
- Everything goes into **one shared database** (a Google Sheet), and every phone updates within a minute.

**Privacy and abuse protection:**
- A one-time notice (also in Settings) says what is shared: reports and votes always; jolt locations only if the rider allows it; live location, routes and home area never.
- No name, phone number or account. Each phone sends only a random code, so the database counts one phone once: a phone cannot confirm a pothole twice, vote "gone" twice, or create a pothole from its own jolts. Each phone can send at most 60 updates per 10 minutes (1,000 for all phones together). A determined attacker could still fake many phone codes; a public launch would add sign-in.

**Works offline:** at first start the rider chooses their town (10 km) or district (25 km); its map and potholes are saved on the phone automatically, so warnings work with no signal.

## 3. How it works

```
 Rider's phone (web app, works offline)                      Shared database
 ┌───────────────────────────────────────────┐   every 1 min  ┌────────────────────────┐
 │ GPS ─▶ position smoothing ─▶ warning logic │ ◀────────────▶ │ Google Sheet + Apps     │
 │ motion sensor ─▶ jolt detector ─▶ review   │   reports,     │ Script web app          │
 │ map (Leaflet) + saved map pieces           │   votes        │  • merges reports <15 m │
 │ vibration + voice (speech synthesis)       │                │  • 2+ reports=confirmed │
 │ service worker: offline app + maps         │                │  • Gone votes=repaired  │
 └───────────────────────────────────────────┘                │  • imports Google Form  │
                                                               └────────────────────────┘
```

**Warning logic** (`app/index.html`, function `check`):
1. GPS fixes rougher than ±35 m are ignored; positions are smoothed; direction is taken over the last 8–15 m so jitter does not swing it.
2. Only potholes inside a ±35° cone ahead are considered.
3. Warning distance = max(100 m, speed × 7 s), capped at 220 m, plus up to 20 m for GPS error. Night/Rain mode starts from 150 m.
4. A pothole within 60 m behind the first one is announced in the same sentence; 4 or more within 200 m trigger one bad-stretch warning.
5. Every warning vibrates; the voice speaks at most once every 15 s (a bad-stretch warning may speak 6 s after the last sentence). Speech is never cut off, except by a bad-stretch warning.

**Auto-detect** (`onMotion`, `onJolt`): the linear acceleration is compared with the recent road shake; a spike above 0.56 g counts only when the rider is above 11 km/h, GPS is better than ±25 m, the phone is steady (gravity direction stable, i.e. mounted, not in a pocket) and at least 20 m / 2 s after the previous one. Size: under 1 g small, 1–1.7 g medium, above 1.7 g deep. A jolt right after hard braking is tagged "maybe speed breaker". When the ride ends, the jolts are sent with a random ride ID (no name, no account).

**Database rules** (`backend/sheet-api.gs`): reports within 15 m merge into one pothole (the worse size is kept); 2 or more reports make it *confirmed*; 2 "Gone" votes (1 if it was reported only once) mark it *repaired*; a new report resets the votes. Jolts from auto-detect wait in a `Jolts` tab: a jolt within 15 m of a pothole confirms it; otherwise, once a jolt from a **different ride** lands within 15 m (in the last 30 days), the spot becomes a new *confirmed* pothole with the worst size felt. Google Form answers and an `Import` tab for bulk data are merged in on every read. Short Google Maps links (maps.app.goo.gl) are followed to read the location.

**Offline** (`app/sw.js`): the app files are cached; map pieces the rider looks at are kept (up to 1,500, oldest removed); the chosen town/district is saved into a separate store that is never trimmed, and the phone is asked to protect it from clean-up. If a map source fails, the app switches automatically: CARTO → OpenStreetMap → Esri.

**Files**

| Path | What it is |
|---|---|
| `app/` | The web app. These files are what gets deployed. |
| `app/index.html` | Whole app: map, warnings, auto-detect, sharing, settings |
| `app/sw.js` | Service worker: offline app and maps |
| `app/base-data.js` | 650 public potholes from BBMP (see section 5) |
| `backend/sheet-api.gs` | Google Apps Script: the shared database API |
| `backend/form-setup.gs` | Creates the public Google Form and its response sheet |
| `data/` | Source rows and script that build `app/base-data.js` |
| `tools/warning-voice-demo.html` | Listen to the warnings for any speed and pothole layout |
| `tests/` | Automated browser tests used during development (see section 6) |

## 4. Setup and run

**Use it:** open the live link on an Android phone in Chrome → menu → *Add to Home screen*. At first start, choose your area. Put the phone in a handlebar mount, open **Ride**, and ride. *Settings → Start simulated ride* shows the warnings without riding.

**Deploy your own copy (no coding):**
1. Go to app.netlify.com → *Add new site → Deploy manually* and drag in the `app` folder (or a ZIP of it). Any static host works (GitHub Pages too).
2. *Shared database (optional, a database is already built in):* create a Google Form with `backend/form-setup.gs` or use any Google Sheet → *Extensions → Apps Script* → paste `backend/sheet-api.gs` → run `setup` and allow → *Deploy → New deployment → Web app* (Execute as: Me, Access: Anyone) → copy the `/exec` link → in the app, *Data → Use a different database* → paste it. To make it the default for everyone, replace `BUILTIN_SERVER` in `app/index.html`.
3. *Map key (optional):* the clean map uses a free CARTO basemaps key (`BUILTIN_CARTO_KEY` in `app/index.html`). Get your own at carto.com/basemaps/apikey, or paste one in *Settings*.

**Rebuild the base data:** `python3 data/make_base_data.py` (run from the repository folder).

**Run the tests:** Python 3 with Playwright (`pip install playwright && playwright install chromium`) and a local copy of Leaflet 1.9.4. The scripts contain the file paths of our development machine; change them to your folders before running.

## 5. Data or components

**Data**
- **Base layer:** BBMP *Fix My Street* pothole complaints, Bengaluru, May–June 2022, published by OpenCity (data.opencity.in/dataset/bbmp-fix-my-street-data). Of 16,545 city-wide complaints, we took the densest 3 km area (HBR Layout, Nagavara, Kammanahalli, Banasavadi and nearby wards), removed rejected and repaired complaints (1,466 → 1,014), and merged complaints within 15 m, giving **650 potholes** (253 large, 341 medium, 56 small; 221 reported more than once). Only location, size, ward and road type were kept: **complainants' names and phone numbers were removed.** Colours show recorded size, not depth. Many of these may have been repaired since 2022.
- **Live data:** reports from the app, auto-detect and the Google Form, in the shared Google Sheet.
- **Maps:** © OpenStreetMap contributors, © CARTO, Esri. Place search: Photon (komoot) on OpenStreetMap, with Nominatim as backup. Routes: the public OSRM router (project-osrm.org), with routing.openstreetmap.de as backup. Both are free public services with fair-use limits, fine for a demo; a public launch would use a paid or self-hosted router.

**Components and cost**

| Item | Cost |
|---|---|
| Web app hosting (Netlify free tier) | ₹0 |
| Database (Google Sheet + Apps Script, free quotas) | ₹0 |
| Map (CARTO free key, up to 5 million map pieces a month) | ₹0 |
| Rider's own Android phone + handlebar mount | mount about ₹200–400 |
| *Phase 2:* fleet sensor (ESP32, MPU6050 motion sensor, NEO-6M GPS, SIM or Wi-Fi link, case, wiring) for buses and delivery bikes | about ₹1,200–1,500 per unit (estimate) |

## 6. Results

All results below are from **automated tests on a computer** (Chromium browser, simulated GPS and motion sensor, a copy of the database rules), plus one test against the **real Google Sheet database** over the internet. *Real road results: to be added after our test ride.*

| Test | Conditions | Result |
|---|---|---|
| Warnings on real BBMP potholes | Simulated ride, HBR Layout, 30 km/h, 451 m | 9 potholes passed, warned **17.5 s** early on average; bad-stretch warnings fired |
| Two potholes at high speed | 72 km/h, deep at 80 m and medium at 120 m | One combined sentence, nothing cut off; on a steady ride the warning comes at about **140 m (7 s)** |
| Turn handling | 30 km/h, 90° turn, pothole 70 m after the corner | Warned **60 m (7 s)** before it, right after the turn |
| Route awareness | L-shaped route; one pothole on the route after the turn, one 70 m straight ahead past the turn (off the route) | Without a destination: warned about both. **With a destination: warned only about the one on the route**, then "You have arrived" |
| Route choice | Two routes to the same place over real BBMP data | Fastest: 9 potholes (6 deep). Other: 4 (all medium), tagged "Fewest potholes" |
| Abuse rules (backend, fake sheet) | Same phone reports twice, votes "gone" twice, sends jolts on 2 rides; 70 writes in 10 min | Counted once each; repaired only after 2 different phones; pothole from jolts only with 2 phones; 10 of 70 writes blocked |
| Bad stretch | Simulated ride through BBMP stretches | 2 "bad road" warnings, and every pothole inside still got its 40 m reminder buzz (13 buzzes; before the fix: 0) |
| Voice and vibration check | Settings › "Test voice and vibration" on a working Android phone, an iPhone and a phone with no voice engine | Names the cause each time: media volume, iPhones cannot vibrate, install Speech Services by Google |
| Noisy GPS | ±2 m jitter, two fixes at ±60 m | Rough fixes ignored, no late warnings |
| Auto-detect | Mounted phone, 30 km/h, jolts of 1.2 g, 2.0 g, 0.8 g | All 3 found and sized correctly |
| Auto-detect false alarms | Phone in pocket / walking / rough road with no potholes | **0** false potholes in each case |
| Crowd confirmation of jolts (real database) | Jolts sent to the live Google Sheet: 2 from one ride, then 1 from a second ride, then 1 from a third | Same ride twice: stayed hidden. Second ride: became a confirmed pothole ("2 different rides felt this spot"). Third ride: added one more confirmation |
| Fewer voice warnings | 43 km/h, 3 potholes 90 m apart (about 7 s apart) | 3 warning buzzes + 3 reminder buzzes, but only 2 spoken sentences (15 s apart) instead of 3 |
| Sharing | Two phones, copy of database rules | Pothole added on phone A appeared on phone B after **54 s**; confirmations and offline reports synced |
| Real database | Requests to the live Google Sheet from another website | Add, merge into *confirmed*, 2 Gone votes → removed: all worked; each request took 3–5 s |
| Offline | Real service worker, internet switched off, app reopened | Saved town and district maps, browsed areas and all potholes shown; never-visited areas blank as expected |
| Map failure | Main map blocked, then second map blocked too | Switched to the backup map each time |

**Where it fails or is weak**
- **Not yet tested on a real phone on a real road.** Phone GPS on a moving bike can be 5–15 m off.
- The **screen must stay on** while riding; a web app cannot run with the screen off (Google Maps can because it is a native app).
- **iPhone:** web apps cannot vibrate, so voice is the only alert; not tested on iPhone.
- **Auto-detect thresholds are untuned** for real roads; speed breakers and rail crossings can look like potholes. Needing 2 different rides at the same spot filters out one-off bumps, but a speed breaker that everyone hits will still be marked.
- **Route awareness needs a destination:** with a destination set, warnings follow the route. Without one, just before a turn it can warn about a pothole straight ahead on the road you are leaving.
- **Directions need internet** (the route is fetched online); warnings on a chosen route keep working offline once the route is loaded. RoadGuard shows turns on screen but does not speak them; spoken turns open in Google Maps.
- Left/right position cannot be detected automatically; depth is only a rough estimate from jolts.
- The Google Sheet database is slow (3–5 s per request) and limited by free quotas: fine for a pilot, not for a whole city.
- No protection against false reports beyond the voting rules.
- The base data is old (2022) and covers one area of Bengaluru.

## 7. Demo and pitch links

- **Demo video (2 min):** *add Google Drive link*
- **Pitch deck:** *add link*
- **Idea document (Card 01):** *add link*
- **Live app:** [https://super-chebakia-d435dd.netlify.app](https://super-chebakia-d435dd.netlify.app)

## 8. Team

| Member | Role | What they built |
|---|---|---|
| *Name 1* | *e.g. Lead, app testing* | *fill in* |
| *Name 2* | *e.g. Data and Google Form* | *fill in* |
| *Name 3* | *e.g. Field data and test rides* | *fill in* |
| *Name 4* | *e.g. Video and deck* | *fill in* |

*Development note: parts of the code and documents were written with the help of an AI assistant (Claude); the team designed the idea, collected data, tested and made the decisions.*

**Next steps (Phase 2):** a native Android app (works with the screen off), a Bluetooth handlebar buzzer, a ₹1,200–1,500 sensor unit for buses and delivery fleets so the map updates itself, EV dashboard integration with makers, pothole history and repair prediction, and a proper database for city scale.
