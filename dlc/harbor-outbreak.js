// Dead Zone: Haven — sample DLC pack: "Harbor Outbreak"
// Use this file as a template for your own content packs.
DZ.DLC.register({
  id: 'harbor',
  name: 'Harbor Outbreak',
  version: '1.0',
  desc: 'Adds a west-coast harbor with docks and a lighthouse, the Drowned infected, an Exotic harpoon gun and the "Lighthouse Keeper" mission.',

  weapons: {
    harpoon: { name: 'Tidebreaker Harpoon', cls: 'Exotic Launcher', dmg: 130, rof: 0.75, mag: 3, reload: 2.2, spread: 0.01, range: 540, noise: 140, pellets: 1, auto: false, dlcOnly: true },
  },
  zombies: {
    drowned: { name: 'Drowned', hp: 85, speed: 36, chase: 100, dmg: 11, color: '#5f8794', size: 13, xp: 14 },
  },
  buildings: {
    fishery: { name: 'Fishery', loot: [{ w: 6, v: 'food' }, { w: 3, v: 'materials' }, { w: 2, v: 'fuel' }, { w: 1, v: 'item' }] },
  },

  // Called during world generation (deterministic: only use the rng given)
  mapHook(W, R) {
    const T = W.T, y0 = 58, y1 = 112;
    for (let y = y0; y < y1; y++) {
      const shore = 6 + Math.floor(Math.sin(y * 0.3) * 1.5 + R() * 1.2);
      for (let x = 0; x < shore + 4; x++) {
        const t0 = W.tile(x, y);
        if (W.zone[W.idx(x, y)] || t0 === T.WALL || t0 === T.FLOOR || t0 === T.DOOR) continue;
        if (x < shore) W.setTile(x, y, T.WATER);
        else if (W.tile(x, y) === T.TREE || W.tile(x, y) === T.GRASS) W.setTile(x, y, T.SAND);
      }
    }
    // piers
    for (const py of [70, 86, 100]) for (let x = 2; x < 9; x++) for (const yy of [py, py + 1]) { const t = W.tile(x, yy); if (t === T.WATER || t === T.SAND || t === T.TREE) W.setTile(x, yy, T.DOCK); }
    // lighthouse on a sandy point
    const lx = 7, ly = 61;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) W.setTile(lx + i, ly + j, T.SAND);
    W.setTile(lx, ly, T.WALL);
    W.poi.lighthouse = { x: (lx + 1) * 32 + 16, y: (ly + 2) * 32 + 16 };
    // coastal buildings become fisheries
    for (const b of W.buildings) if (b.x < 26 && b.y > y0 - 6 && b.y < y1 && b.type === 'house' && R() < 0.6) b.type = 'fishery';
  },

  // Optional: override what infected spawn where
  zombieType(x, y) {
    if (x < 14 * 32 && y > 56 * 32 && y < 114 * 32 && Math.random() < 0.55) return 'drowned';
    return null;
  },

  missions: [{
    id: 'harbor_lighthouse',
    weight: () => (!DZ.G.state.flags.lighthouse && DZ.G.state.day >= 2 && DZ.World.poi.lighthouse ? 1.3 : 0),
    create: () => {
      const L = DZ.World.poi.lighthouse;
      return {
        title: 'DLC: The Lighthouse Keeper', giver: 'Radio',
        desc: 'An old keeper is signalling from the harbor lighthouse. He says he has "something that bites back" for anyone who clears the Drowned off his pier.',
        objectives: [
          { t: 'goto', x: L.x, y: L.y, r: 80, label: 'Reach the lighthouse on the west coast' },
          { t: 'defend', secs: 40, waves: 2, at: { x: L.x, y: L.y }, label: 'Clear the Drowned from the pier' },
        ],
        rewards: { xp: 300, influence: 80, items: [DZ.E.makeGun('harpoon', 5, Math.max(1, DZ.G.player.level))] },
      };
    },
    complete: () => { DZ.G.state.flags.lighthouse = 1; DZ.G.state.history.push('Helped the Lighthouse Keeper'); },
  }],

  onNewGame(state) { /* e.g. give a starting bonus */ },
  onDayStart(state) { if (Math.random() < 0.3) state.res.food += 1; /* the harbor washes up supplies */ },
});
