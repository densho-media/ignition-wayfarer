// What the blade inspection shows, as plain values: the link that carries it, the section under a point and the words for a shut section.
export const VIEWS = ['ship', 'alone', 'cut'];
export const SHOWS = ['heat', 'service'];
export const START = { blade: 3, view: 'ship', section: 3, show: null, shut: null };

export function readBladeLink(hash) {
  const asked = /(?:^|[#&])blade=([\w.]+)/.exec(hash)?.[1].split('.') ?? [];
  const numbered = (letters, last) => { const n = asked.map(a => RegExp(`^${letters}(\\d)$`).exec(a)?.[1]).find(Boolean); return n !== undefined && Number(n) <= last ? Number(n) : null; };
  const blade = Number(asked[0]);
  return {
    blade: [1, 2, 3].includes(blade) ? blade : START.blade,
    view: VIEWS.find(v => asked.includes(v)) ?? START.view,
    section: numbered('S', 6) ?? START.section,
    show: SHOWS.find(v => asked.includes(v)) ?? null,
    shut: numbered('shut', 6),
  };
}

export const bladeLink = ({ blade, view, section, show, shut }) =>
  `blade=${[blade, view !== START.view && view, `S${section}`, show, shut !== null && `shut${shut}`].filter(Boolean).join('.')}`;

export const sectionAt = (x, sections) => sections.findIndex(({ x: [aft, front] }) => x >= aft && x <= front);

const gigawatts = W => (W / 1e9).toFixed(1);
export function shutOutcome({ heat }, { share, shut }) {
  const fits = shut.drive_share >= 1;
  return {
    fits,
    lost_percent: share * 100,
    limit_GW: gigawatts(shut.limit_W), planned_GW: gigawatts(heat.limit_W), drive_GW: gigawatts(heat.drive_W),
    drive_percent: Math.round(shut.drive_share * 100),
    hotter_K: Math.round(shut.sheet_K - heat.sheet_K),
  };
}
