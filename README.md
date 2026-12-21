# Dead Zone: Haven

A zombie survival sandbox that runs in the browser on phones and desktops. It mixes:

- **State of Decay**: a home base, a community of playable survivors, scavenging runs, outposts, Plague Hearts, hordes, permadeath and blood plague.
- **The Division**: gear rarities from Worn to Exotic, talents, gear score, a contaminated Dark Zone with helicopter extraction, Vulture control points to liberate, and skills (auto turret, recon pulse, chem heal, decoy).
- **The Sims**: character creation, needs (Hunger, Energy, Social, Fun), traits, moods and moodlets, relationships, friendships and rivalries, and survivors who live out their own days at base.

It's all plain HTML, CSS and JavaScript: no build step, no frameworks, and no image or audio files. Sound is synthesized in the browser.

---

## Play it on GitHub Pages

1. Create a new repository on GitHub, for example `dead-zone-haven`.
2. Upload **everything in this folder** (keep the folder structure) with **Add file → Upload files**, then commit.
3. Go to **Settings → Pages**. Under *Build and deployment*, pick **Deploy from a branch**, choose `main` and `/ (root)`, then save.
4. After a minute your game is live at `https://<your-username>.github.io/dead-zone-haven/`.
5. On your phone, open that link and use **Add to Home Screen**. The game then runs full-screen and works offline.

To test on your computer, run `python3 -m http.server` in the folder and open `http://localhost:8000`. You can also just double-click `index.html`, but online co-op and offline caching need a web server.

---

## Controls

The game now plays like a classic handheld monster-catching RPG: a pixel-art overworld you walk tile by tile, with a slight camera tilt and followers in single file. Fights happen two ways: shoot or sneak-attack zombies from a distance, or let one reach you (or press ⚔) to open the classic turn-based battle screen (FIGHT / BAG / SQUAD / RUN). All art is original and drawn in code. Settings → Graphics switches to the 3D third-person version.

**Pixel mode on a phone**
- Left thumb: walk one tile at a time (a quick tap just turns you). Hold the stick at the edge to run.
- ✹ FIRE: shoots the nearest threat you're facing, up to about 9 tiles away. Hit an enemy before it notices you for a sneak attack.
- 🤫 Sneak: crouch in tall grass to hide. A **?** above a zombie means it's suspicious; a **!** means it has spotted you.
- ⚔ BATTLE, or a zombie reaching you: opens the battle screen. FIGHT has four moves: your gun, Aimed Shot, your melee weapon, and Quick Jab. BAG holds medicine and grenades, SQUAD shows your followers, and RUN tries to escape.

**Phone (landscape works best)**
- Left thumb: move. Hold the stick at its edge to sprint.
- Right side of the screen: drag to look around.
- ✹ FIRE: shoots where the crosshair points. ◎ AIM: aims down the sights (zoom, tighter spread). Drag either button to keep turning while you shoot. Aim assist is on by default.
- ⛉ COVER: runs you to the cover shown by the white bracket and keeps you behind it. Slide along it with the stick, aim or fire to peek out, and pull away to leave. Cover blocks most incoming fire.
- 🌿 Tall grass: crouch (🤫) in it to stay hidden. Enemies that haven't noticed you show a yellow ?, and a red ! when they spot you. Hitting an unaware enemy is a sneak attack for 2.5× damage.
- 🎒 Holster: puts your weapon on your back (or hip) so you move faster and quieter. Aiming or firing draws it again.
- ⚔ BATTLE: starts a turn-based battle with up to four nearby enemies, with your followers joining in. A turn-order timeline shows who acts next. Choose Agile (weaker, you act again sooner), Normal or Strong (harder hit, longer wait), then Fire, Strike, Heal, Grenade or Run. Screamers call in more infected and Bloaters burst.
- Cars: walk up to a car that isn't a wreck and press the yellow button to drive. Steer with the stick and run down the infected. The car takes damage, and you get out with the yellow button.
- Buttons along the bottom: Skill 1 and Skill 2, Heal, Grenade, Sneak, Swap weapon, Reload, Melee.
- Yellow button: interact (search, talk, deposit, build, drive, extract).
- ☰ and the small buttons open Gear, People, Base, Missions and Map.
- Settings: look sensitivity, invert look, and which shoulder the camera sits over.

**Keyboard and mouse**
- WASD: move. Mouse: look (click the game to lock the pointer). Left click: fire. Right click: aim. Z: toggle aim. Space: cover. Shift: sprint. C: sneak. Y: holster. K: start a battle.
- E: interact and drive. R: reload. V: melee. Q and F: skills. H: heal. G: grenade. 1: swap weapon.
- I: gear. J: missions. B: base. M: map. Esc: menu.

---

## Features

### Character customisation
Realistic 3D humans with a live, drag-to-spin preview:
- **Body:** male or female, and body type (Slim, Average, Athletic, Buff, Heavy). Clothes and gear reshape to fit each body type.
- **Look:** 7 skin tones, 10 hairstyles, 10 hair colours, eye colour, and face details (glasses, and so on).
- **Clothing:** 12 outfits, each in its original colours or re-dyed, plus 4 shoe styles.
- **Masks:** bandana, surgical mask, gas mask, balaclava, neon respirator.
- **Headwear:** beanie, cap, combat helmet, fedora.
- **Gear:** tactical vest with pouches, gloves, knee pads, backpack, with a gear colour.
- **Cyberware:** face circuits, chrome arm, optic visor, neon tattoos, with a neon accent colour.
- **Story setup:** 6 backgrounds (each with a starting weapon and skill), 2 of 16 traits, difficulty, permadeath on or off, and an optional world seed.

Survivors, raiders and zombies use the same system: Vultures wear balaclavas or bandanas with vests, Enclave guards wear helmets and plate carriers, and zombies get random builds, torn clothes and left-over gear.

### Graphics
Three.js renderer with physically based materials, a dynamic sky, sun shadows, bloom, ambient occlusion, filmic tone mapping and a day/night cycle. Choose a follow camera or an over-the-shoulder camera, and High, Medium or Low quality (phones default to Medium; Low uses lighter zombie models). A 2D renderer is available in Settings for very old devices.

### Sandbox world
A procedurally generated 160×160-tile map built from a seed: suburbs, downtown, farmland, lakes and forests. It also has the walled **Dark Zone**, the friendly **Enclave** trading camp, three **Vulture** control points, a radio tower, and Plague Hearts that spread over time. Searched buildings restock after 5 days.

### Smart NPCs
- **Zombies** have sight cones that narrow at night and when you sneak. They hear gunshots, sprinting and noisy searches, and they investigate, chase, search where they last saw you and alert each other. Screamers summon more infected, Bloaters explode, Ferals are faster at night, and Juggernauts are tanks.
- **Raiders** find real cover, alternate between hiding and peeking, fire in bursts, flank you if you stay still, throw grenades to flush you out, call for backup and retreat to heal.
- **Survivors** use a Sims-style utility AI. They pick between eating, sleeping, socialising, having fun, working their assigned role, guarding and healing, based on their needs, traits and the time of day. They form friendships and rivalries on their own, defend the base, or flee if they're cowardly.
- **Followers** fight alongside you, heal themselves and catch up if they fall behind.

### Dynamic missions that react to you
A mission director rolls new missions every morning, weighted by what's happening in your world:
- Food or medicine running low leads to supply runs.
- Plague Hearts near the base lead to clean-up missions, and if you ignore them a horde attacks.
- Two survivors who become rivals lead to a *Bad Blood* mission where you take a side or try to mediate.
- A survivor who trusts you enough asks you for a personal favour, and doing it can give them a new trait.
- A blood plague infection starts a race to find a cure before they turn.
- If the Vultures demand tribute and you refuse, they raid your base. If you pay, their demands grow, and you can end up allied with them, which angers the Enclave.
- The story chain **The Signal** branches three ways (Enclave alliance, Vulture pact, or broadcast to everyone), and each path changes factions, prices, patrols and who attacks you.
- You'll also get rescues (recruit them or send them to the Enclave), bounties, Dark Zone extractions, control points and outposts.

Every major choice goes into **Story** in the menu.

### Base building
Bunks, Kitchen, Garden, Workshop (crafting and gear upgrades), Infirmary, Watchtower, Lounge, Radio and Generator, each with up to 3 levels. You can assign roles (Gardener, Cook, Medic, Guard, Builder, Radio Op) and claim up to 4 outposts. Fast travel takes you to the base, outposts, liberated safehouses and the Enclave.

### Saving
- **Autosave** happens at least 20 seconds apart: every morning, after missions, on major events and when you leave the tab.
- **Manual saves** go in 3 slots, from Menu → System.
- **Export and import** save files as `.json`, so you can back them up or move them to another device.

Saves live in the browser's `localStorage`. Clearing your browser data deletes them, so export important runs.

### DLC and content packs
Packs are plain JS files in `/dlc`. The included **Harbor Outbreak** pack adds a west-coast harbor with piers and a lighthouse, the *Drowned* infected, an Exotic harpoon gun and a new mission.

To make your own pack:
1. Copy `dlc/harbor-outbreak.js` to a new file, for example `dlc/my-pack.js`, and change the `id`.
2. Add the file to `DLC_FILES` in `js/dlc.js`, and to `FILES` in `sw.js` so it works offline.
3. A pack can add `weapons`, `melee`, `zombies`, `consumables`, `traits`, `facilities`, `buildings` and `missions` (mission templates), and can define `mapHook(world, rng)`, `zombieType(x, y)`, `onNewGame(state)` and `onDayStart(state)`.

Players can switch packs on or off from **DLC & Content Packs** on the title screen.

### Co-op (Beta)
The host runs the world: zombies, raiders and missions. Guests bring their own character and keep the XP and loot they earn when they go home.
- **Same device:** open the game in two tabs. One taps **Host in this tab** and the other taps **Join from this tab**.
- **Online:** the host taps **Host online** and shares the 6-letter code. A friend loads their character, enters the code and joins. This uses WebRTC peer-to-peer through the free public PeerJS service, loaded only when you use it.

Current limits: guests' own missions are paused while they're visiting, containers sync one way (guest to host), and very unreliable networks may drop the connection.

---

## Project structure

```
index.html          Page layout and script order
css/style.css       All styling, phone-first
js/util.js          Seeded RNG, maths, event bus, heap
js/data.js          Weapons, gear, traits, skills, facilities, zombies (DLC can extend)
js/world.js         Procedural map, collision, line of sight, A* pathfinding
js/entities.js      People, items and loot, combat, damage
js/ai.js            Zombie, raider, survivor, follower and turret AI
js/base.js          Community, needs, daily cycle, facilities, crafting, trading, social interactions
js/missions.js      Mission director and all mission templates
js/save.js          Autosave, slots, export and import
js/input.js         Touch twin-stick, buttons, keyboard and mouse
js/render.js        2D fallback renderer
js/render3d.js      3D renderer: world, lighting, post-processing, camera
js/humans.js        Realistic skinned humans: body types, clothing, gear, bone animation
js/lib/             three.js r147, post-processing passes, GLTFLoader
assets/humans/      Generated human models (.glb), textures, humans.json
tools/build_humans.py  Rebuilds assets/humans from MakeHuman data
js/net.js           Co-op networking
js/ui.js            Title, character creator, HUD, menus and dialogs
js/game.js          Main loop, player control, interactions, spawning, day and night
js/main.js          Boot
dlc/                Content packs
sw.js, manifest.json, icons/   Installable, offline-capable app
```

## Single-file version
`tools/build_demo.py` packs the whole game, including the character models, into one HTML file (about 20 MB) that runs just by opening it, with no server or internet. Run `python3 tools/build_demo.py` to rebuild `dead-zone-haven-demo.html`. Realistic characters need a recent browser (Chrome 80+, Safari 16.4+); older browsers fall back to simple models.

## Human models and credits
Bodies, skins, hair, clothes and shoes come from the **MakeHuman** community assets (CC0, public domain) in the `ara3d-data` npm package. `tools/build_humans.py` converts them into game-ready skinned GLB files: it bakes body shapes, adds Slim/Athletic/Buff/Heavy morph targets, and generates the conforming masks, headwear and gear. To rebuild:

```
npm pack ara3d-data && tar xzf ara3d-data-*.tgz
python3 tools/build_humans.py ./package/assets assets/humans
```

The models are about 15 MB in total but load lazily, so a session only downloads the parts it shows. The service worker caches them for offline play after the first load.

## Ideas for what to add next
Vehicles, more maps as DLC, more survivor professions, base attack layouts, controller support, and a small server so online co-op has a persistent shared world.

## Sprite pack (pixel mode)

Pixel mode can use real pixel art cut from free Craftpix packs ("Main Character's Home", "Cursed Land",
and the guns / melee / protective-suit icon packs). The cut sprites live in `assets/pack/atlas.png`.
If that folder is missing, the game falls back to its own drawn pixel art.

Rebuild the atlas from the downloaded packs:

    python3 tools/build_pack.py <home>/Tiled_files <cursed-land>/Tiled_files <guns>/"1 Icons" <melee>/"1 Icons" <suits>/"1 Icons"/Iconset10.png

Craftpix's licence lets you use these in your games but not share the image files on their own.
Keep the repository **private**, or delete `assets/pack/` before making it public.

### Characters (pixel mode)

`tools/build_chars.py` builds `assets/pack/chars.png` from the free **Adventurer** pack and **Pixel Crawler**
(by Anokolisa): the Adventurer, Knight, Rogue, Wizard and Peasant are playable survivors, raiders use a
recoloured Rogue, and the skeleton and orc crews are recoloured into the zombie types.

    python3 tools/build_chars.py "<FREE_Adventurer 2D Pixel Art>" "<Pixel Crawler - Free Pack>"

The new game screen (pixel mode) lets you pick your survivor and starting gun, melee weapon and gear.
These licences also forbid sharing the image files on their own, so the same rule applies: keep the repo private.
