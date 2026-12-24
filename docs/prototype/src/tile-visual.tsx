import React from 'react';
// Every tile is drawn in code as a flat picture, coloured like a real Hong Kong set
const G = '#0a7a4b', R = '#d0102c', B = '#1746a2', K = '#111';
const NUM = ['', '一', '二', '三', '四', '伍', '六', '七', '八', '九'];
const font = '"Noto Serif HK","PMingLiU","Songti TC",serif';
const Dot = ({ x, y, r, c }: any) => <g><circle cx={x} cy={y} r={r} fill={c} /><circle cx={x} cy={y} r={r * 0.62} fill="none" stroke="#fff" strokeWidth={r * 0.18} /><circle cx={x} cy={y} r={r * 0.2} fill="#fff" /></g>;
const Stick = ({ x, y, h = 20, c = G, a = 0 }: any) => <g transform={`translate(${x} ${y}) rotate(${a})`}><rect x={-3.2} y={-h / 2} width={6.4} height={h} rx={3.2} fill={c} /><path d={`M-4.4 0H4.4`} stroke="#fff" strokeWidth={1.8} /></g>;
const DOTS: Record<number, [number, number, string][]> = {
  2: [[30, 23, G], [30, 57, B]], 3: [[15, 18, B], [30, 40, R], [45, 62, G]], 4: [[17, 23, B], [43, 23, G], [17, 57, G], [43, 57, B]],
  5: [[16, 19, B], [44, 19, G], [30, 40, R], [16, 61, G], [44, 61, B]], 6: [[18, 17, G], [42, 17, G], [18, 42, R], [42, 42, R], [18, 63, R], [42, 63, R]],
  7: [[13, 13, G], [30, 21, G], [47, 29, G], [18, 47, R], [42, 47, R], [18, 66, R], [42, 66, R]],
  8: [14, 31, 49, 66].flatMap(y => [[19, y, B], [41, y, B]] as [number, number, string][]),
  9: [[17, B], [40, R], [63, G]].flatMap(([y, c]) => [13, 30, 47].map(x => [x, y, c] as [number, number, string])),
};
const row = (xs: number[], y: number, c = G) => xs.map(x => [x, y, c] as [number, number, string]);
const BAMS: Record<number, [number, number, string][]> = {
  2: [[30, 23, G], [30, 57, G]], 3: [[30, 23, G], [18, 57, G], [42, 57, G]], 4: [...row([18, 42], 23), ...row([18, 42], 57)],
  5: [...row([14, 46], 23), [30, 40, R], ...row([14, 46], 57)], 6: [...row([14, 30, 46], 23), ...row([14, 30, 46], 57)],
  7: [[30, 16, R], ...row([14, 30, 46], 40), ...row([14, 30, 46], 64)], 8: [], 9: [16, 40, 64].flatMap(y => [[14, y, G], [30, y, R], [46, y, G]] as [number, number, string][]),
};
const Char = ({ t, c, y = 53, s = 42 }: any) => <text x={30} y={y} textAnchor="middle" fontSize={s} fontWeight={900} fill={c} fontFamily={font}>{t}</text>;

function face(id: string) {
  const one: Record<string, [string, string]> = { east: ['東', B], south: ['南', B], west: ['西', B], north: ['北', B], red: ['中', R], green: ['發', G] };
  if (one[id]) return <Char t={one[id][0]} c={one[id][1]} y={55} s={44} />;
  if (id === 'white') return <><rect x={11} y={12} width={38} height={56} rx={3} fill="none" stroke={B} strokeWidth={4} /><rect x={17} y={18} width={26} height={44} fill="none" stroke={B} strokeWidth={1.6} /></>;
  if (/^[sf]\d$/.test(id)) {
    const n = Number(id[1]), season = id[0] === 's', c = [R, B, G, '#c25a00'][n - 1];
    return <><text x={9} y={18} fontSize={15} fontWeight={700} fill={c} fontFamily="Poppins,Arial,sans-serif">{n}</text><Char t={(season ? '春夏秋冬' : '梅蘭竹菊')[n - 1]} c={c} y={42} s={28} />
      {season ? <g transform="translate(30 61)"><circle r={6} fill={c} />{[0, 45, 90, 135].map(a => <path key={a} d="M0 -11V-8M0 8V11" stroke={c} strokeWidth={2.4} transform={`rotate(${a})`} />)}</g>
        : <g transform="translate(30 61)">{[0, 72, 144, 216, 288].map(a => <circle key={a} cy={-6} r={4.6} fill={c} transform={`rotate(${a})`} />)}<circle r={3} fill="#ffc72c" /></g>}</>;
  }
  const n = Number(id[0]), s = id[1];
  if (s === 'w') return <><Char t={NUM[n]} c={B} y={36} s={30} /><Char t="萬" c={R} y={69} s={30} /></>;
  if (s === 'd') return n === 1 ? <><Dot x={30} y={40} r={22} c={G} /><circle cx={30} cy={40} r={9} fill={R} /><circle cx={30} cy={40} r={3} fill="#fff" /></> : <>{DOTS[n].map(([x, y, c], i) => <Dot key={i} x={x} y={y} c={c} r={{ 2: 13, 3: 11, 4: 11, 5: 10, 6: 9.4, 7: 8, 8: 8, 9: 8 }[n]} />)}</>;
  if (n === 1) return <g><path d="M22 66L14 76M25 66L24 77" stroke={R} strokeWidth={2.6} strokeLinecap="round" /><path d="M20 42C14 54 8 60 5 72C20 72 40 66 44 46C46 36 42 30 36 30C28 30 24 35 20 42Z" fill={G} /><path d="M24 48C22 58 15 64 10 69C24 67 36 61 37 47Z" fill={B} /><circle cx={39} cy={21} r={10} fill={G} /><path d="M48 18L58 22L48 25Z" fill={R} /><path d="M34 11L30 4M39 10L39 3M44 12L48 5" stroke={R} strokeWidth={2.6} strokeLinecap="round" /><circle cx={42} cy={19} r={2.6} fill="#fff" /></g>;
  if (n === 8) return <>{[[13, 23, 0], [24, 23, 32], [36, 23, -32], [47, 23, 0], [13, 57, 0], [24, 57, -32], [36, 57, 32], [47, 57, 0]].map(([x, y, a], i) => <Stick key={i} x={x} y={y} a={a} h={25} />)}</>;
  return <>{BAMS[n].map(([x, y, c], i) => <Stick key={i} x={x} y={y} c={c} h={n > 6 ? 20 : 27} />)}</>;
}
const NAMES: Record<string, string> = { east: '東', south: '南', west: '西', north: '北', red: '紅中', green: '發財', white: '白板' };
export const tileName = (id: string) => NAMES[id] || (/^[sf]\d$/.test(id) ? (id[0] === 's' ? '春夏秋冬' : '梅蘭竹菊')[Number(id[1]) - 1] : NUM[Number(id[0])] + { w: '萬', d: '筒', b: '索' }[id[1] as 'w']);

export default function TileVisual({ tileId, w = 48 }: { tileId: string; w?: number; key?: any }) {
  return (
    <svg viewBox="0 0 64 92" width={w} height={w * 92 / 64} role="img" aria-label={tileName(tileId)} style={{ flex: 'none', display: 'block' }}>
      <rect x={1} y={5} width={62} height={86} rx={8} fill={G} /><rect x={1} y={1} width={62} height={83} rx={8} fill="#fff" stroke={K} strokeWidth={1.6} />
      <g transform="translate(2 2.5)">{face(tileId)}</g>
    </svg>
  );
}
