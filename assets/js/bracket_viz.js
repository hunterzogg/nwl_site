// Lays out a bracket tree. rounds = [{title, slots: [html, ...], join: 'pair' | 'line' | 'none'}].
// Slot counts must halve (or stay the same, with join 'line') from one round to the next. slotH is the first round's slot height in px.
function bvRender(rounds, slotH) {
  slotH = slotH || 118;
  const n0 = rounds[0].slots.length;
  const cols = rounds.map((r, ri) => {
    const w = n0 / r.slots.length;
    const slots = r.slots.map((html, i) => {
      const join = r.join || 'none';
      const out = join === 'pair' ? (i % 2 === 0 ? 'top' : 'bot') : join === 'line' ? 'line' : '';
      return `<div class="bv-slot ${out} ${ri ? 'in' : ''}" style="flex:${w}"><div class="bv-box">${html}</div></div>`;
    }).join('');
    return `<div class="bv-col"><div class="bv-h">${r.title}</div><div class="bv-body" style="height:${n0 * slotH}px">${slots}</div></div>`;
  }).join('');
  return `<div class="bv-scroll"><div class="bv">${cols}</div></div><p class="bv-swipe">Swipe sideways to follow the bracket →</p>`;
}
