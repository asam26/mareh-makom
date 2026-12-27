/* which lookup file holds a spelling, and a spelling without its inner ו and י (so רימון finds רמון) */
export const shard = k => { let h = 0; for (const c of k) h = (h * 31 + c.charCodeAt(0)) % 997; return h };
export const skel = x => x[0] + x.slice(1, -1).replace(/[וי]/g, '') + x.slice(-1);
