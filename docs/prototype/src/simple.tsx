/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */
import React, { useState } from 'react';
import { MatchSession, HandState, GameRecord, Meld, Wind } from '../types';
import { calculateScore, GLOSSARY_HANDS } from '../utils/mahjongCalculator';
import { seatWindFor, chipsOf } from '../table';
import TileVisual from './TileVisual';
import { ArrowLeft, ArrowRight, Camera, Volume2, Check, Coins, DoorClosed, Flower2, Grab, Hand, Moon, Mountain, Pencil, RefreshCw, Sun, Trash2, Trophy } from 'lucide-react';

type Say = (zh: string, en: string) => string;
export const card = 'bg-white border-2 border-black rounded-3xl';
export const gold = 'inline-flex items-center justify-center gap-3 bg-[#c8102e] text-white font-bold px-7 min-h-16 rounded-3xl text-2xl hover:bg-black disabled:bg-[#767676] disabled:cursor-not-allowed';
export const quiet = 'inline-flex items-center justify-center gap-3 bg-white border-2 border-black text-black font-bold px-5 min-h-16 rounded-3xl text-xl hover:bg-black hover:text-white';
const choice = 'flex flex-col items-center justify-center gap-2 rounded-3xl border-2 border-black min-h-24 text-3xl font-bold p-2 ';
const on = 'bg-[#0a6b43] text-white';
const off = 'bg-white text-black hover:bg-[#e6f3ec]';
const signed = (n: number) => (n > 0 ? `+${n}` : `${n}`);
const Small = ({ tiles, w = 36 }: { tiles: string[]; w?: number; key?: any }) => <span className="inline-flex gap-1 pointer-events-none">{tiles.map((t, i) => <TileVisual key={i} tileId={t} w={w} />)}</span>;
const PAYS = 'text-[#c8102e]';

// ---------- 枱: the table
export function Table({ session, save, host, L, onScore }: { session: MatchSession; save: (s: MatchSession) => void; host: boolean; L: Say; onScore: () => void; key?: string }) {
  const [open, setOpen] = useState(false);
  const spot = ['col-start-3 row-start-2', 'col-start-2 row-start-3', 'col-start-1 row-start-2', 'col-start-2 row-start-1'];
  return (
    <div className="max-w-xl mx-auto space-y-5">
      <div className="grid grid-cols-3 grid-rows-[1fr_1fr_1fr] gap-1 aspect-[1/1.08] rounded-[2rem] bg-[#0a6b43] p-2 text-white">
        {session.players.map((p, i) => (
          <div key={p.id} className={`${spot[i]} flex flex-col items-center justify-center gap-0.5 min-w-0 min-h-0`}>
            <TileVisual tileId={seatWindFor(i, session.dealerIndex)} w={36} />
            <span className="text-lg leading-tight font-bold flex items-center gap-1.5 max-w-full">{i === session.dealerIndex && <span className="bg-[#ffc72c] text-black rounded-lg px-1.5">莊</span>}<span className="truncate">{p.name}</span></span>
            <span className="text-3xl font-bold leading-none">{chipsOf(session, p.id)}</span>
          </div>
        ))}
        <div className="col-start-2 row-start-2 flex items-center justify-center"><div className="rounded-full bg-[#ffc72c] w-24 h-24 sm:w-36 sm:h-36 flex items-center justify-center"><TileVisual tileId={session.prevailingWind} w={46} /></div></div>
      </div>
      {host && <button id="score" className={`${gold} w-full min-h-20 text-3xl`} onClick={onScore}><Trophy size={36} />{L('食糊！', 'Someone won!')}</button>}
      {host && <button id="settings" aria-expanded={open} className={`${quiet} w-full`} onClick={() => setOpen(!open)}><RefreshCw size={26} />{L('轉圈 / 轉莊', 'Change round or dealer')}</button>}
      {open && host && (
        <div className={`${card} p-5 space-y-5`}>
          <h2 className="text-xl font-bold text-[#0a6b43]">{L('圈', 'Round')}</h2>
          <div className="grid grid-cols-4 gap-2">{(['east', 'south', 'west', 'north'] as Wind[]).map(w => <button key={w} className={`${choice} min-h-16 ${session.prevailingWind === w ? on : off}`} aria-pressed={session.prevailingWind === w} onClick={() => save({ ...session, prevailingWind: w })}><TileVisual tileId={w} w={44} /></button>)}</div>
          <h2 className="text-xl font-bold text-[#0a6b43]">{L('莊', 'Dealer')}</h2>
          <div className="grid grid-cols-4 gap-2">{session.players.map((p, i) => <button key={p.id} className={`${choice} min-h-16 ${session.dealerIndex === i ? on : off}`} aria-pressed={session.dealerIndex === i} onClick={() => save({ ...session, dealerIndex: i, consecutiveDealerWins: 0 })}><TileVisual tileId={seatWindFor(i, session.dealerIndex)} w={36} /><span className="truncate max-w-full px-1">{p.name}</span></button>)}</div>
        </div>
      )}
    </div>
  );
}

// ---------- 食糊: one question at a time
const ICONS: Record<string, typeof Sun> = { rob: Grab, bloom: Flower2, last: Moon, heaven: Sun, earth: Mountain };
const EMPTY: HandState = { melds: [], eye: null, flowers: [], concealedHand: false, selfDrawn: true, winningTile: null, extras: [] };
const ORPHANS = ['1w', '9w', '1d', '9d', '1b', '9b', 'south', 'west', 'north', 'red', 'green', 'white'];
export function Score({ session, editing, L, zh, onDone, onCancel }: { session: MatchSession; editing: GameRecord | null; L: Say; zh: boolean; onDone: (s: MatchSession, r: GameRecord) => void; onCancel: () => void; key?: string }) {
  const [step, setStep] = useState(editing ? 4 : 0);
  const [winner, setWinner] = useState(editing?.winnerId || '');
  const [from, setFrom] = useState(editing?.loserId || '');
  const [hand, setHand] = useState<HandState>(editing?.hand || EMPTY);
  const [mode, setMode] = useState<'chow' | 'pung' | 'kong' | 'eye'>('pung');
  const [suit, setSuit] = useState('w');

  const dealer = editing ? editing.dealerIndex : session.dealerIndex;
  const round = editing ? editing.prevailingWind : session.prevailingWind;
  const name = (id: string) => session.players.find(p => p.id === id)?.name;
  const seatOf = (id: string) => seatWindFor(session.players.findIndex(p => p.id === id), dealer);
  const self = from === 'self-drawn';
  const winnerDeals = session.players[dealer].id === winner;
  const orphans = hand.melds.length === 1 && hand.melds[0].tiles.length === 12;
  const full = orphans || (hand.melds.length === 4 && !!hand.eye);
  // Only the extras that are possible for this win
  const EXTRAS = [
    ['rob', '搶槓', 'Robbed a kong', !self], ['bloom', '槓上開花', 'Kong tile', self], ['last', '海底撈月', 'Last tile', self],
    ['heaven', '天胡', 'First draw', self && winnerDeals], ['earth', '地胡', 'First round', !winnerDeals],
  ].filter(x => x[3]) as [string, string, string, boolean][];
  const played: HandState = { ...hand, selfDrawn: self, extras: (hand.extras || []).filter(x => EXTRAS.some(e => e[0] === x)) };
  const r = calculateScore(played, seatWindFor(session.players.findIndex(p => p.id === winner), dealer), round, session.minFan);
  const ok = r.isValid && r.points > 0;
  // 半銃: the discarder pays full points, the other two pay half each. 自摸: all three pay full points.
  const payments: Record<string, number> = { [winner]: 0 };
  for (const p of session.players) if (p.id !== winner) {
    const pays = self || p.id === from ? r.points : r.points / 2;
    payments[p.id] = -pays;
    payments[winner] += pays;
  }

  const used = (t: string) => [...hand.melds.flatMap(m => m.tiles), ...(hand.eye || [])].filter(x => x === t).length;
  const needs = { chow: 1, pung: 3, kong: 4, eye: 2 }[mode];
  const setFull = mode === 'eye' ? !!hand.eye : hand.melds.length >= 4;
  const add = (tiles: string[]) => {
    if (mode === 'eye') return setHand({ ...hand, eye: tiles });
    const meld: Meld = { id: `${Date.now()}`, type: mode, tiles, isConcealed: hand.concealedHand };
    setHand({ ...hand, melds: [...hand.melds, meld] });
    if (hand.melds.length === 3 && !hand.eye) setMode('eye');
  };
  const options = suit === 'z' ? ['east', 'south', 'west', 'north', 'red', 'green', 'white'] : Array.from({ length: 9 }, (_, i) => `${i + 1}${suit}`);
  const flip = (list: string[], x: string) => (list.includes(x) ? list.filter(y => y !== x) : [...list, x]);

  const record = () => {
    const rec: GameRecord = {
      id: editing?.id || `r${Date.now()}`, timestamp: editing?.timestamp || new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }),
      winnerId: winner, loserId: from, fan: r.totalFan, points: r.points, handNameZh: r.handNameZh, handNameEn: r.handNameEn, detailTranslations: { zh: '', en: '' }, payments, hand: played, dealerIndex: dealer, prevailingWind: round,
    };
    if (editing) return onDone({ ...session, ledger: session.ledger.map(x => (x.id === rec.id ? rec : x)) }, rec);
    // 莊 wins and stays. Otherwise the deal moves to the next seat.
    onDone({ ...session, ledger: [rec, ...session.ledger], dealerIndex: winnerDeals ? dealer : (dealer + 1) % 4, consecutiveDealerWins: winnerDeals ? session.consecutiveDealerWins + 1 : 0 }, rec);
  };

  const titles = [L('邊個食糊？', 'Who won?'), L('點食？', 'How?'), L('咩牌？', 'Which tiles?'), L('有冇花？', 'Any flowers?'), ''];
  const next = (disabled = false) => <button id="next" className={`${gold} w-full min-h-20`} disabled={disabled} onClick={() => setStep(step + 1)}>{L('下一步', 'Next')}<ArrowRight size={32} /></button>;

  return (
    <div className="max-w-xl mx-auto space-y-5">
      <div className="flex items-center gap-4">
        <button id="back" className={quiet} onClick={() => (step === 0 ? onCancel() : setStep(step - 1))}><ArrowLeft size={28} />{L('返去', 'Back')}</button>
        <div className="flex gap-2 ml-auto" role="img" aria-label={L(`第 ${step + 1} 步，共 5 步`, `Step ${step + 1} of 5`)}>{[0, 1, 2, 3, 4].map(i => <span key={i} className={`h-3 w-8 rounded-full ${i <= step ? 'bg-[#0a6b43]' : 'bg-[#d3d9d5]'}`} />)}</div>
      </div>
      {titles[step] && <h1 className="text-4xl font-bold text-[#0a6b43] text-center">{titles[step]}</h1>}

      {step === 0 && <div className="grid grid-cols-2 gap-3">{session.players.map(p => (
        <button key={p.id} className={`${choice} min-h-32 text-4xl ${winner === p.id ? on : off}`} onClick={() => { setWinner(p.id); if (from === p.id) setFrom(''); setStep(1); }}><TileVisual tileId={seatOf(p.id)} w={56} /><span className="truncate max-w-full px-2">{p.name}</span></button>))}</div>}

      {step === 1 && <div className="space-y-3">
        <button id="self" className={`${choice} w-full min-h-32 text-4xl ${self ? on : off}`} onClick={() => { setFrom('self-drawn'); setStep(2); }}><Hand size={52} />{L('自摸', 'Self-drawn')}</button>
        <div className="grid grid-cols-3 gap-3">{session.players.filter(p => p.id !== winner).map(p => (
          <button key={p.id} className={`${choice} min-h-32 ${from === p.id ? on : off}`} onClick={() => { setFrom(p.id); setStep(2); }}><TileVisual tileId={seatOf(p.id)} w={48} /><span className="truncate max-w-full px-2">{p.name}</span><span className="text-xl font-sans">{L('出銃', 'discarded')}</span></button>))}</div>
      </div>}

      {step === 2 && <>
        <div className="flex flex-wrap justify-center gap-2 min-h-[76px]">
          {hand.melds.map((m, i) => <button key={m.id + i} aria-label={L('拎走呢組', 'Remove this set')} className="rounded-xl border-2 border-black bg-white p-1.5" onClick={() => setHand({ ...hand, melds: hand.melds.filter((_, k) => k !== i), eye: orphans ? null : hand.eye })}><Small tiles={m.tiles} w={orphans ? 20 : 32} /></button>)}
          {!orphans && Array.from({ length: 4 - hand.melds.length }, (_, i) => <span key={i} className="w-24 h-[60px] rounded-xl border-2 border-dashed border-[#767676]" />)}
          {hand.eye ? <button aria-label={L('拎走對眼', 'Remove the pair')} className="rounded-xl border-2 border-black bg-white p-1.5" onClick={() => setHand({ ...hand, eye: null, melds: orphans ? [] : hand.melds })}><Small tiles={hand.eye} w={orphans ? 20 : 32} /></button> : <span className="w-16 h-[60px] rounded-xl border-2 border-dashed border-[#767676]" />}
        </div>
        {full ? next() : <>
          <div className="grid grid-cols-4 gap-2">{([['chow', '上', 'Chow', ['1d', '2d', '3d']], ['pung', '碰', 'Pung', ['red', 'red', 'red']], ['kong', '槓', 'Kong', ['5d', '5d', '5d', '5d']], ['eye', '眼', 'Pair', ['green', 'green']]] as const).map(([m, a, b, pic]) => (
            <button key={m} id={`mode-${m}`} aria-pressed={mode === m} className={`${choice} min-h-16 ${zh ? '' : 'text-xl'} ${mode === m ? on : off}`} onClick={() => { setMode(m); if (m === 'chow' && suit === 'z') setSuit('w'); }}><span className="flex -space-x-2 pointer-events-none">{pic.map((t, i) => <TileVisual key={i} tileId={t} w={m === 'kong' ? 22 : 25} />)}</span>{L(a, b)}</button>))}</div>
          <div className="grid grid-cols-4 gap-2">{([['w', '萬', '1w'], ['d', '筒', '1d'], ['b', '索', '1b'], ['z', '字', 'red']]).map(([s, a, pic]) => (
            <button key={s} id={`suit-${s}`} disabled={s === 'z' && mode === 'chow'} aria-pressed={suit === s} className={`${choice} min-h-16 disabled:opacity-30 ${suit === s ? on : off}`} aria-label={a} onClick={() => setSuit(s)}><TileVisual tileId={pic} w={40} /></button>))}</div>
          {mode === 'chow' ? (
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">{options.slice(0, 7).map((t, i) => {
              const set = [t, options[i + 1], options[i + 2]];
              return <button key={t} disabled={setFull || set.some(x => used(x) > 3)} className="tile rounded-3xl bg-white border-2 border-black hover:bg-[#e6f3ec] py-3 flex justify-center disabled:opacity-30" onClick={() => add(set)}><Small tiles={set} w={45} /></button>;
            })}</div>
          ) : (
            <div className="grid grid-cols-5 gap-2 justify-items-center">{options.map(t => (
              <button key={t} disabled={setFull || used(t) + needs > 4} className="tile rounded-xl disabled:opacity-30 hover:-translate-y-1 transition-transform" onClick={() => add(Array(needs).fill(t))}><Small tiles={[t]} w={60} /></button>))}</div>
          )}
          {!hand.melds.length && !hand.eye && <button id="photo" className={`${quiet} w-full`} onClick={() => setHand({ ...hand, melds: ['2w', '5w', '8w'].map((t, i) => ({ id: 'p' + i, type: 'pung' as const, tiles: [t, t, t], isConcealed: false })).concat([{ id: 'p3', type: 'pung', tiles: ['red', 'red', 'red'], isConcealed: false }]), eye: ['9w', '9w'] })}><Camera size={34} />{L('影相（示範）', 'Take a photo (demo)')}</button>}
          {!hand.melds.length && !hand.eye && <button id="orphans" className={`${quiet} w-full`} onClick={() => setHand({ ...hand, melds: [{ id: 'o', type: 'pung', tiles: ORPHANS, isConcealed: true }], eye: ['east', 'east'] })}>{L('十三幺', 'Thirteen Orphans')}</button>}
        </>}
      </>}

      {step === 3 && <>
        <div className="grid grid-cols-4 gap-3 justify-items-center">{['s1', 's2', 's3', 's4', 'f1', 'f2', 'f3', 'f4'].map(f => {
          const has = hand.flowers.includes(f);
          return <button key={f} id={f} aria-pressed={has} className={`rounded-2xl p-2 border-4 ${has ? 'border-[#0a6b43] bg-[#0a6b43]' : 'border-transparent'}`} onClick={() => setHand({ ...hand, flowers: flip(hand.flowers, f) })}><Small tiles={[f]} w={58} /></button>;
        })}</div>
        <h2 className="text-2xl font-bold text-[#0a6b43] text-center pt-2">{L('仲有冇？', 'Anything else?')}</h2>
        <div className="grid grid-cols-2 gap-3">
          <button id="closed" aria-pressed={hand.concealedHand} className={`${choice} min-h-16 text-2xl ${hand.concealedHand ? on : off}`} onClick={() => setHand({ ...hand, concealedHand: !hand.concealedHand })}><DoorClosed size={34} />{L('門前清', 'Concealed')}</button>
          {EXTRAS.map(([id, a, b]) => { const Icon = ICONS[id]; return <button key={id} aria-pressed={played.extras!.includes(id)} className={`${choice} min-h-16 text-2xl ${played.extras!.includes(id) ? on : off}`} onClick={() => setHand({ ...hand, extras: flip(hand.extras || [], id) })}><Icon size={34} />{L(a, b)}</button>; })}
        </div>
        {next()}
      </>}

      {step === 4 && <>
        <div className={`${card} p-6 text-center space-y-4`}>
          <p className="text-3xl font-bold flex items-center justify-center gap-3"><TileVisual tileId={seatOf(winner)} w={44} />{name(winner)} {self ? L('自摸', 'self-drew') : L('食糊', 'won')}</p>
          <p className="font-bold text-[#0a6b43] leading-none text-8xl">{r.totalFan}<span className="text-4xl ml-2">{L('番', 'fan')}</span></p>
          <ul className="text-xl divide-y divide-black/20 text-left">{r.breakdown.map((b, i) => <li key={i} className="flex justify-between gap-4 py-2"><span>{zh ? b.nameZh : b.nameEn}</span><b className="text-[#0a6b43]">{b.fan}</b></li>)}</ul>
        </div>
        {ok ? <div className="grid grid-cols-3 gap-3 text-center">{session.players.filter(p => p.id !== winner).map(p => <div key={p.id} className="rounded-2xl bg-[#eef1ee] py-4"><span className="flex justify-center"><TileVisual tileId={seatOf(p.id)} w={36} /></span><span className="block text-xl font-bold truncate px-2">{p.name} {L('俾', 'pays')}</span><span className="block text-4xl font-bold text-[#c8102e]">{-payments[p.id]}</span></div>)}</div>
          : <p role="alert" className="rounded-2xl bg-[#c8102e] text-white text-2xl font-bold text-center p-5">{L(`唔夠 ${session.minFan} 番`, `Needs ${session.minFan} fan`)}</p>}
        {ok && 'speechSynthesis' in window && <button id="speak" className={`${quiet} w-full`} onClick={() => {
          const u = new SpeechSynthesisUtterance(L(`${name(winner)}，${r.totalFan}番。`, `${name(winner)}, ${r.totalFan} fan. `) + session.players.filter(p => p.id !== winner).map(p => L(`${p.name}俾${-payments[p.id]}`, `${p.name} pays ${-payments[p.id]}`)).join(L('，', ', ')));
          u.lang = zh ? 'zh-HK' : 'en-GB'; speechSynthesis.cancel(); speechSynthesis.speak(u);
        }}><Volume2 size={34} />{L('讀出嚟', 'Read it out')}</button>}
        <button id="record" className={`${gold} w-full min-h-20 text-3xl`} disabled={!ok} onClick={record}><Check size={36} />{L('記低', 'Save')}</button>
      </>}
    </div>
  );
}

// ---------- 記賬: tap a hand to see more
export function Ledger({ session, host, L, zh, onEdit, onDelete }: { session: MatchSession; host: boolean; L: Say; zh: boolean; onEdit: (r: GameRecord) => void; onDelete: (r: GameRecord) => void }) {
  const [open, setOpen] = useState('');
  if (!session.ledger.length) return <p className={`${card} max-w-xl mx-auto py-16 text-center text-2xl`}>{L('未有記錄', 'Nothing yet')}</p>;
  return (
    <ol className="max-w-xl mx-auto space-y-3">{session.ledger.map(r => (
      <li key={r.id} className={card}>
        <button aria-expanded={open === r.id} className="row w-full flex items-center gap-4 p-5 text-left" onClick={() => setOpen(open === r.id ? '' : r.id)}>
          <TileVisual tileId={seatWindFor(session.players.findIndex(p => p.id === r.winnerId), r.dealerIndex)} w={44} />
          <span className="text-4xl font-bold truncate">{session.players.find(p => p.id === r.winnerId)?.name}</span>
          <span className="text-xl flex-1 flex items-center gap-2">{r.loserId === 'self-drawn' ? <Hand size={26} /> : <Coins size={26} />}{r.loserId === 'self-drawn' ? L('自摸', 'self-drawn') : L('食糊', 'won')}</span>
          <span className="text-3xl font-bold text-[#0a6b43] whitespace-nowrap">{r.fan} {L('番', 'fan')}</span>
        </button>
        {open === r.id && <div className="px-5 pb-5 space-y-4">
          <p className="text-xl">{(zh ? r.handNameZh : r.handNameEn).replace(/ \(.*/, '')}</p>
          <div className="flex flex-wrap gap-2">{[...r.hand.melds.map(m => m.tiles), r.hand.eye || [], r.hand.flowers].filter(t => t.length).map((t, i) => <Small key={i} tiles={t} w={30} />)}</div>
          <div className="grid grid-cols-4 gap-2 text-center">{session.players.map(p => <div key={p.id} className="rounded-xl bg-[#eef1ee] py-2"><span className="block text-lg truncate px-1">{p.name}</span><b className={`text-xl ${r.payments[p.id] > 0 ? 'text-[#0a6b43]' : 'text-[#c8102e]'}`}>{signed(r.payments[p.id])}</b></div>)}</div>
          {host && <div className="grid grid-cols-2 gap-3"><button className={quiet} onClick={() => onEdit(r)}><Pencil size={20} />{L('改', 'Edit')}</button><button className={quiet} onClick={() => onDelete(r)}><Trash2 size={20} />{L('刪除', 'Delete')}</button></div>}
        </div>}
      </li>))}</ol>
  );
}

// ---------- 番種: name, fan, picture
export function Guide({ L, zh }: { L: Say; zh: boolean }) {
  return (
    <ul className="grid md:grid-cols-2 gap-3">{[...GLOSSARY_HANDS].sort((a, b) => a.fan - b.fan).map(g => (
      <li key={g.id} className={`${card} p-5 space-y-3`}>
        <div className="flex justify-between items-baseline gap-4 font-bold"><h2 className="text-3xl">{zh ? g.nameZh : g.nameEn}</h2><span className="text-3xl text-[#0a6b43] whitespace-nowrap">{g.fan} {L('番', 'fan')}</span></div>
        <div className="flex flex-wrap gap-1">{g.exampleTiles.map((t, i) => <Small key={i} tiles={[t]} w={36} />)}</div>
      </li>))}</ul>
  );
}
