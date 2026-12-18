// Clawd's idle activities, pure: plan() gives the steps of one, pick() chooses which, gap() how long he waits before the next.
// step = { clip, ms? } a loop clip held for ms (the pet leaves it at the end of a cycle), or a one-shot played to its end;
// { clip, go: { min, max, v: [calm, normal, active] } } a loop clip while he walks min..max px across the floor at v px/s (the strips
// face right: the pet mirrors them going left).
// book..nap are the short ones, reproduced from reference videos; camping chains four of them; cook..sweep are little stories of
// 40 to 100 s drawn by scripts/clawd/activities/; tree and snowman are Christmas ones (state.christmas: Clawd.christmas).
export const NAMES = ['book', 'joy', 'bike', 'carry', 'broom', 'row', 'fish', 'campfire', 'binoc', 'photo', 'nap',
                      'camping', 'cook', 'game', 'garden', 'paint', 'guitar', 'gym', 'tower', 'knit', 'movie', 'stars', 'zen', 'sweep', 'tree', 'snowman'];
const WEIGHT = { book: 2, joy: 1.5, bike: 1, carry: 1, broom: 1, row: 1, fish: 1.5, campfire: 0.5, binoc: 0.5, photo: 0.5, nap: 0.5,
                 camping: 2.5, cook: 3, game: 3, garden: 3, paint: 3, guitar: 3, gym: 3, tower: 3, knit: 3, movie: 3, stars: 4, zen: 3, sweep: 2.5, tree: 5, snowman: 5 };
const OUTSIDE = ['bike', 'carry', 'broom', 'row', 'fish', 'campfire', 'binoc', 'photo', 'nap', 'camping', 'garden', 'stars'];  // not in the rain or the snow
const DAYLIGHT = ['binoc', 'photo', 'garden'];
const QUIET = ['book', 'joy', 'nap', 'guitar', 'knit', 'movie', 'stars', 'zen'];  // all he has the energy for when he is tired
const CHRISTMAS = ['tree', 'snowman'];  // only at Christmas; the snowman out in the snow, not in the rain
const GAP = { calm: [60000, 150000], normal: [20000, 55000], active: [8000, 25000] };

const between = (rnd, a, b) => Math.round(a + rnd() * (b - a));
const times = (n, f) => { const out = []; for (let i = 0; i < n; i++) out.push(...f(i)); return out; };  // plain loop: Qt's JS engine lacks some Array statics
const shuffled = (rnd, list) => {
  const out = list.slice();
  for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)), swap = out[i]; out[i] = out[j]; out[j] = swap; }
  return out;
};

export function plan(name, rnd) {
  const hold = (clip, a, b) => ({ clip, ms: between(rnd, a, b) }), once = clip => ({ clip });
  switch (name) {
    case 'book':   // settles into a long reading loop, blinking now and then
      return [...times(between(rnd, 8, 12), () => [hold('book_idle', 4000, 7000), once('book_blink')]), hold('book_idle', 4000, 7000)];
    case 'joy':    // sits happy, stretches every few seconds
      return [...times(between(rnd, 10, 16), () => [hold('content_idle', 2500, 5000), once('content_bounce')]), hold('content_idle', 1200, 2000)];
    case 'bike': return [{ clip: 'bike_ride', go: { min: 250, max: 700, v: [100, 150, 220] } }];
    case 'carry': return [{ clip: 'carry_walk', go: { min: 200, max: 500, v: [30, 60, 100] } }];
    case 'broom': return [{ clip: 'broom_fly', go: { min: 400, max: 900, v: [150, 220, 300] } }];
    case 'row': return [hold('boat_idle', 2000, 3500), once('boat_row_in'), { clip: 'boat_row', go: { min: 35, max: 60, v: [0.75, 1, 1.25] } }, once('boat_row_out'), hold('boat_idle', 1500, 2500)];
    case 'fish': return [hold('boat_idle', 1500, 2500), once('boat_fish_in'), hold('boat_fish_wait', 4000, 7000), once('boat_fish_catch'), hold('boat_fish_wait', 3000, 5000),
                         once('boat_fish_out'), once('boat_bino'), once('boat_row_brief'), hold('boat_idle', 1200, 2000)];
    case 'campfire': return [hold('camp_stand', 1000, 1500), once('camp_fire_build'), hold('camp_fire_burn', 7000, 12000), once('camp_fire_die'), hold('camp_stand', 1000, 1500)];
    case 'binoc': return [hold('camp_stand', 800, 1200), once('camp_binoc_raise'), hold('camp_binoc_look_right', 3000, 5000), once('camp_binoc_flip_left'),
                          hold('camp_binoc_look_left', 3000, 5000), once('camp_binoc_lower'), hold('camp_stand', 600, 1000)];
    case 'photo': return [hold('camp_stand', 800, 1200), once('camp_camera_raise'), once('camp_camera_shoot'), once('camp_camera_away'), hold('camp_stand', 800, 1200)];
    case 'nap': return [hold('camp_stand', 800, 1200), once('camp_lie_down'), hold('camp_lie_idle', 7000, 14000), once('camp_stand_up'), hold('camp_stand', 1000, 1500)];
    case 'camping': return [...plan('photo', rnd), ...plan('binoc', rnd), ...plan('campfire', rnd), ...plan('nap', rnd)];
    case 'cook':     // three vegetables in any order, a soup that simmers, then he eats it
      return [once('cook_in'), ...shuffled(rnd, ['cook_chop_1', 'cook_chop_2', 'cook_chop_3']).map(once), hold('cook_stir', 8000, 12000), once('cook_taste'), hold('cook_stir', 3000, 5000),
              once('cook_salt'), hold('cook_stir', 6000, 10000), once('cook_serve'), ...times(between(rnd, 4, 6), () => [once('cook_eat')]), once('cook_end')];
    case 'game': {   // he loses to the boss once or twice before he beats it
      const level = () => hold('game_play', 9000, 15000), boss = () => hold('game_boss', 4500, 8000);
      return [once('game_in'), ...times(between(rnd, 1, 2), () => [level(), boss(), once('game_lose')]), level(), boss(), once('game_win'), once('game_out')];
    }
    case 'garden': {
      const flower = rnd() < 0.5 ? 'sun' : 'tulip';
      return [once('garden_in'), once('garden_water_0'), hold('garden_wait_0', 6000, 11000), once('garden_sprout'), once('garden_water_1'), ...(rnd() < 0.7 ? [once('garden_sing')] : []), hold('garden_wait_1', 6000, 11000), once('garden_grow'),
              once('garden_water_2'), hold('garden_wait_2', 5000, 9000), once('garden_bloom_' + flower), hold('garden_admire_' + flower, 7000, 12000), once('garden_out_' + flower)];
    }
    case 'paint': {  // one to three pictures, never the same twice
      const pictures = shuffled(rnd, ['duck', 'sunset', 'self']).slice(0, between(rnd, 1, 3));
      return [once('paint_in'), ...times(pictures.length, i => ['1', '2', 'look_1', '3', 'look_2', '4', 'done'].map(part => once(`paint_${pictures[i]}_${part}`))), once('paint_out')];
    }
    case 'guitar': return [once('guitar_in'), hold('guitar_play', 7000, 11000), hold('guitar_sing', 5000, 8000), hold('guitar_play', 5000, 8000), hold('guitar_solo', 4000, 7000),
                           ...(rnd() < 0.5 ? [hold('guitar_play', 4000, 7000)] : []), hold('guitar_sing', 6000, 10000), once('guitar_out')];
    case 'gym': {    // light sets, then the big plates: they win the first time
      const set = () => [...times(between(rnd, 3, 5), () => [once('gym_lift')]), hold('gym_pant', 3000, 5000)];
      return [once('gym_in'), ...set(), ...set(), once('gym_swap'), once('gym_fail'), once('gym_drink'), ...(rnd() < 0.35 ? [once('gym_fail'), once('gym_drink')] : []),
              ...times(between(rnd, 1, 2), () => [once('gym_heavy')]), once('gym_flex')];
    }
    case 'tower': {  // it falls once or twice at the fifth cube; the sixth deserves a star
      const upTo = n => times(n, i => [once('tower_' + (i + 1)), ...(i === 3 && rnd() < 0.6 ? [once('tower_wobble_4')] : [])]);
      return [once('tower_in'), ...times(between(rnd, 1, 2), () => [...upTo(5), once('tower_fall_5')]), ...upTo(6), once('tower_wobble_6'), once('tower_done')];
    }
    case 'knit': return [once('knit_in'), hold('knit_1', 7000, 11000), once('knit_fast_1'), hold('knit_2', 6000, 10000), once('knit_count'), ...(rnd() < 0.7 ? [hold('knit_2', 2500, 5000), once('knit_tug')] : []),
                         hold('knit_2', 4000, 7000), once('knit_fast_2'), hold('knit_3', 5000, 9000), once('knit_wear')];
    case 'movie': {  // the joke, the monster and the sad part come in any order
      const scenes = shuffled(rnd, ['movie_laugh', 'movie_scare', 'movie_cry']);
      return [once('movie_in'), hold('movie_watch', 6000, 10000), ...times(scenes.length, i => [once(scenes[i]), hold('movie_watch', 5000, 9000)]), once('movie_end')];
    }
    case 'stars': {
      const sights = shuffled(rnd, ['stars_planet', 'stars_shoot', 'stars_draw']);
      return [once('stars_in'), hold('stars_look', 5000, 9000), ...times(sights.length, i => [once(sights[i]), hold('stars_look', 4000, 8000)]), once('stars_out')];
    }
    case 'zen': return [once('zen_in'), hold('zen_breathe', 9000, 15000), once('zen_tree'), hold('zen_breathe', 4000, 9000), once('zen_rise'), hold('zen_float', 7000, 14000), once('zen_fall'), once('zen_out')];
    case 'sweep': {  // back and forth along the floor
      const go = () => ({ clip: 'sweep_go', go: { min: 180, max: 420, v: [25, 45, 70] } });
      return [once('sweep_in'), go(), once('sweep_rest'), go(), once('sweep_sneeze'), go(), once('sweep_dance'), go(), once('sweep_out')];
    }
    case 'tree':     // the baubles, red, gold, blue, the garland, the star, then he sits and looks at it lit up
      return [once('tree_in'), once('tree_hang_1'), once('tree_hang_2'), once('tree_hang_3'), once('tree_garland'), once('tree_star'), hold('tree_admire', 12000, 20000), once('tree_out')];
    case 'snowman':
      return [once('snowman_in'), once('snowman_roll'), once('snowman_stack'), once('snowman_face'), hold('snowman_admire', 10000, 18000), once('snowman_out')];
    default: return [];
  }
}

// Whether he would do it right now; state = { mood, sleepy, night, christmas }: his lasting mood (see ClawdPet.qml), his nap is near, it is
// dark outside, it is Christmas for him.
export function suits(name, state) {
  if (CHRISTMAS.indexOf(name) >= 0 && (!state.christmas || name === 'snowman' && state.mood === 'rain')) return false;
  if ((state.mood === 'rain' || state.mood === 'snow') && OUTSIDE.indexOf(name) >= 0) return false;
  if ((state.mood === 'drowsy' || state.mood === 'exhausted' || state.sleepy) && QUIET.indexOf(name) < 0) return false;
  return state.night ? DAYLIGHT.indexOf(name) < 0 : name !== 'stars';
}

// A random activity (weighted) that suits the moment; recent = the last ones, newest last: none of them when there is another choice, and
// never the newest again. `ok(name)` filters out those whose strips the manifest lacks. '' when there is none.
export function pick(recent, rnd, ok, state) {
  const past = [].concat(recent || []), all = NAMES.filter(n => n !== past[past.length - 1] && (!state || suits(n, state)) && (!ok || ok(n)));
  const fresh = all.filter(n => past.indexOf(n) < 0), names = fresh.length ? fresh : all;
  const total = names.reduce((a, n) => a + WEIGHT[n], 0);
  let r = rnd() * total;
  for (const n of names) { r -= WEIGHT[n]; if (r < 0) return n; }
  return names.length ? names[names.length - 1] : '';
}

// The ordinary life (ms) between the end of an activity and the next one, by his speed setting.
export function gap(speed, rnd) {
  const g = GAP[speed] || GAP.normal;
  return between(rnd, g[0], g[1]);
}
