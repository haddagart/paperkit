// paperkit brand for PaperFrame scenes. Every scene: import { brandDesk, loadSign, sign } from './_brand.js';
// Call brandDesk(ctx) where the kit's desk(ctx) would go. Nothing in PaperFrame's engine is edited.
import { F } from '/engine/folio.js';

Object.assign(F, {
  desk: '#fbf3ea', deskLit: '#fbf3ea', paper: '#ffffff',
  ink: '#101010', ink2: '#593c1d', ink3: '#7a5429', rule: '#d8b99c',
  blue: '#7a5429', red: '#593c1d', teal: '#7a5429', green: '#593c1d', gold: '#b18558', orange: '#b18558', purple: '#593c1d', pink: '#b18558',
  hlYellow: '#ebd3be', hlMint: '#f5e0cf', hlBlue: '#d8b99c', hlPink: '#fbf3ea',
  attn: '#d8b99c', ffn: '#ebd3be', norm: '#f5e0cf', embed: '#fbf3ea', linear: '#ebd3be', soft: '#f5e0cf', block: '#fbf3ea',
});

/** flat warm background: no grain, no texture, no vignette */
export function brandDesk(ctx) {
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.fillStyle = F.desk;
  ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.restore();
}

let mark = null;
const SIGNATURE = "__SIGNATURE__";

/** in setup(): await loadSign(env.ep) */
export async function loadSign(ep) {
  const img = new Image();
  img.src = `/${ep}/scenes/_mark.svg`;
  try { await img.decode(); mark = img; } catch { mark = null; }  // no mark file: name only
}

/** signature, top right: use on the cover and the end card */
export function sign(ctx, alpha = 1) {
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = alpha;
  const x = ctx.canvas.width - 56;
  if (mark) { const w = 120, h = w * (mark.naturalHeight / mark.naturalWidth || 0.4); ctx.drawImage(mark, x - w, 40, w, h); }
  ctx.fillStyle = F.ink2;
  ctx.textAlign = 'right';
  ctx.font = '600 30px "Nunito Sans", "Open Sans", sans-serif';
  ctx.fillText(SIGNATURE, x, 130);
  ctx.restore();
}
