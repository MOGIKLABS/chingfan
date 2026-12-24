/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { Language, MatchSession, GameRecord, HandState, Meld } from './types';
import { calculateScore } from './utils/mahjongCalculator';
import { seatWindFor, chipsOf } from './table';
import logo from './logo';
import TileVisual from './components/TileVisual';
import { Table, Score, Ledger, Guide, card, gold, quiet } from './components/Simple';
import { LayoutDashboard, Compass, History, CalendarDays, Plus, Pencil, Trash2, Check, AlertTriangle, X, LogOut, LogIn } from 'lucide-react';

type Tab = 'nights' | 'calculator' | 'glossary' | 'parlour' | 'ledger';
const PLAYERS = ['A', 'B', 'C', 'D'].map((name, i) => ({ id: name, name, seatWind: seatWindFor(i, 0), chips: 1000 }));
const iso = (back: number) => {
  const d = new Date();
  d.setDate(d.getDate() - back);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

// ---- Sample nights, scored by the same calculator as everything else
const set = (type: Meld['type'], tile: string): Meld => {
  const tiles = type === 'chow' ? [0, 1, 2].map(k => `${Number(tile[0]) + k}${tile[1]}`) : Array(type === 'kong' ? 4 : 3).fill(tile);
  return { id: tile + type, type, tiles, isConcealed: false };
};
const sample = (id: string, time: string, dealerIndex: number, winner: string, from: string, melds: Meld[], eye: string, flowers: string[] = [], concealedHand = false): GameRecord => {
  const hand: HandState = { melds, eye: [eye, eye], flowers, concealedHand, selfDrawn: from === 'self-drawn', winningTile: null, extras: [] };
  const r = calculateScore(hand, seatWindFor(PLAYERS.findIndex(p => p.id === winner), dealerIndex), 'east', 3);
  const payments: Record<string, number> = { [winner]: 0 };
  for (const p of PLAYERS) if (p.id !== winner) {
    const pays = from === 'self-drawn' || from === p.id ? r.points : r.points / 2;
    payments[p.id] = -pays;
    payments[winner] += pays;
  }
  return {
    id, timestamp: time, winnerId: winner, loserId: from, fan: r.totalFan, points: r.points, handNameZh: r.handNameZh, handNameEn: r.handNameEn, payments, hand, dealerIndex, prevailingWind: 'east',
    detailTranslations: {
      en: `${winner} won with ${r.handNameEn} (${r.totalFan} Fan, ${r.points} Pts) via ${from === 'self-drawn' ? 'Self-drawn' : 'Feed'}`,
      zh: `${winner} 以 ${r.handNameZh}，${r.points}分，${from === 'self-drawn' ? '自摸' : '食胡'}入賬`,
    },
  };
};
const seed = (): MatchSession[] => [
  {
    id: 'n1', title: '今晚', date: iso(0), prevailingWind: 'east', dealerIndex: 2, consecutiveDealerWins: 0, minFan: 3, players: PLAYERS,
    ledger: [
      sample('h3', '20:41', 1, 'D', 'self-drawn', [set('chow', '1d'), set('chow', '4d'), set('chow', '6d'), set('pung', 'east')], '9d', ['f1']),
      sample('h2', '20:26', 0, 'B', 'C', [set('pung', '2w'), set('pung', '5b'), set('pung', '8d'), set('pung', 'red')], '4b', ['s1']),
      sample('h1', '20:10', 0, 'A', 'B', [set('chow', '1w'), set('chow', '4w'), set('pung', '9w'), set('pung', 'green')], '2w', ['f2']),
    ],
  },
  {
    id: 'n2', title: '上星期', date: iso(7), prevailingWind: 'east', dealerIndex: 1, consecutiveDealerWins: 0, minFan: 3, players: PLAYERS,
    ledger: [sample('h4', '19:32', 0, 'C', 'A', [set('chow', '2b'), set('chow', '4b'), set('pung', '7b'), set('pung', 'white')], '9b', ['f1'])],
  },
];

const input = 'w-full min-h-14 px-4 rounded-xl bg-white border-2 border-black text-black text-xl';

export default function App() {
  const [language, setLanguage] = useState<Language>('zh-HK');
  const [tab, setTab] = useState<Tab>('parlour');
  const [nights, setNights] = useState<MatchSession[]>(seed);
  const [nightId, setNightId] = useState('n1');
  const [me, setMe] = useState<string | null>('A');
  const [msg, setMsg] = useState<{ text: string; bad?: boolean } | null>(null);
  const [editing, setEditing] = useState<GameRecord | null>(null);
  const [ask, setAsk] = useState<{ title: string; body: string; yes: () => void } | null>(null);
  const [form, setForm] = useState<MatchSession | 'new' | null>(null);
  const [joining, setJoining] = useState(false);
  const [err, setErr] = useState('');

  const zh = language === 'zh-HK';
  const L = (a: string, b: string) => (zh ? a : b);
  const host = me === 'A';
  const session = nights.find(n => n.id === nightId);
  const save = (s: MatchSession) => setNights(list => list.map(n => (n.id === s.id ? s : n)));
  const go = (t: Tab, text?: string, bad?: boolean) => {
    setTab(t); setEditing(null); setForm(null); setErr('');
    setMsg(text ? { text, bad } : null);
    window.scrollTo(0, 0);
  };
  const as = (who: string | null) => { setMe(who); setJoining(false); go(who ? 'parlour' : 'nights'); };

  const tabs = [
    { id: 'parlour' as const, icon: LayoutDashboard, zh: '枱', en: 'Table' },
    { id: 'ledger' as const, icon: History, zh: '記賬', en: 'Scores' },
    { id: 'glossary' as const, icon: Compass, zh: '番種', en: 'Hands' },
    { id: 'nights' as const, icon: CalendarDays, zh: '牌局', en: 'Nights' },
  ];

  const login = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const name = String(new FormData(e.currentTarget).get('user')).trim().toUpperCase();
    if (joining) return setErr(L('原型唔會開新戶口，請用 A、B、C 或 D 登入。', 'The prototype does not create accounts. Log in as A, B, C or D.'));
    if (!['A', 'B', 'C', 'D'].includes(name)) return setErr(L('搵唔到呢個用戶。', 'We could not find that username.'));
    setMe(name);
    go('nights', L(`歡迎返嚟，${name}。`, `Welcome back, ${name}.`));
  };

  const saveNight = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const title = String(f.get('title')).trim(), date = String(f.get('date'));
    const names = [0, 1, 2, 3].map(i => String(f.get('p' + i)).trim());
    if (!title || !date || names.some(n => !n)) return setErr(L('請填晒所有格。', 'Fill in every box.'));
    if (new Set(names).size < 4) return setErr(L('四位雀友要用唔同嘅名。', 'Each player needs a different name.'));
    if (form && form !== 'new') {
      save({ ...form, title, date, players: form.players.map((p, i) => ({ ...p, name: names[i] })) });
      return go('nights', L('牌局已更新。', 'Game night saved.'));
    }
    const id = `n${Date.now()}`;
    setNights(list => [{ id, title, date, prevailingWind: 'east', dealerIndex: 0, consecutiveDealerWins: 0, minFan: 3, players: PLAYERS.map((p, i) => ({ ...p, name: names[i] })), ledger: [] }, ...list]);
    setNightId(id);
    go('parlour', L('新牌局開咗，開局大吉！', 'Game night created. Good luck at the table!'));
  };

  const none = (
    <div className={`${card} py-16 px-6 text-center space-y-5`}>
      <p className="text-lg text-black">{L('請先揀一個牌局。', 'Choose a game night first.')}</p>
      <button className={gold} onClick={() => go('nights')}>{L('睇牌局', 'See game nights')}</button>
    </div>
  );

  return (
    <div className="min-h-screen bg-white text-black flex flex-col pb-32">
      <div className="bg-black text-white text-sm px-4 py-1 flex flex-wrap items-center gap-x-1">
        <span className="mr-2">{L('原型測試，用以下身份睇：', 'Prototype only. View as:')}</span>
        {([['A', L('A 主持', 'A, host')], ['B', L('B 雀友', 'B, player')], [null, L('登出', 'Logged out')]] as [string | null, string][]).map(([who, label]) => (
          <button key={label} aria-pressed={me === who} onClick={() => as(who)} className={`px-3 py-2 rounded-lg ${me === who ? 'bg-zinc-200 text-black font-semibold' : 'underline underline-offset-4'}`}>{label}</button>
        ))}
      </div>

      <header className="border-b-2 border-black px-4 py-2">
        <div className="max-w-xl mx-auto flex items-center gap-3">
          <img src={logo} alt="" className="h-14 w-14 rounded-lg" />
          <span className="text-2xl font-bold text-black mr-auto">{L('清番', 'ChingFan')}</span>
          {me && <span className="text-lg font-bold" title={host ? L('主持', 'Host') : L('雀友', 'Player')}>{me}</span>}
          {me && <button aria-label={L('登出', 'Log out')} title={L('登出', 'Log out')} onClick={() => { setMe(null); go('nights', L('登出咗', 'Logged out')); }} className="p-3"><LogOut size={22} /></button>}
          <button id="lang" onClick={() => setLanguage(zh ? 'en' : 'zh-HK')} className="border-2 border-black rounded-xl px-3 min-h-12 text-lg font-bold">{zh ? 'EN' : '中'}</button>
        </div>
      </header>

      {msg && (
        <div role="status" className={`px-4 py-2 text-xl font-bold ${msg.bad ? 'bg-[#c8102e] text-white' : 'bg-[#ffc72c] text-black'}`}>
          <div className="max-w-xl mx-auto flex items-center gap-2">
            {msg.bad ? <AlertTriangle size={18} /> : <Check size={18} />}
            <span className="flex-1">{msg.text}</span>
            <button aria-label={L('關閉', 'Close')} onClick={() => setMsg(null)} className="p-2"><X size={18} /></button>
          </div>
        </div>
      )}

      <main className="flex-grow max-w-7xl mx-auto w-full px-4 py-6">
        {tab === 'glossary' ? <Guide L={L} zh={zh} /> : !me ? (
          <form onSubmit={login} noValidate className={`${card} max-w-md mx-auto p-6 sm:p-8 space-y-5 mt-4`}>
            <h2 className="text-3xl font-bold flex items-center gap-3"><LogIn size={34} />{joining ? L('開新戶口', 'Register') : L('登入', 'Log in')}</h2>
            <label className="block text-lg font-semibold space-y-2"><span>{L('用戶名', 'Username')}</span><input name="user" className={input} autoComplete="off" /></label>
            {!joining && <p className="text-lg">{L('原型用戶：A、B、C 或 D', 'Prototype users: A, B, C or D')}</p>}
            <label className="block text-lg font-semibold space-y-2"><span>{L('密碼', 'Password')}</span><input name="pass" type="password" className={input} autoComplete="off" disabled placeholder={L('原型唔使填', 'Not needed in the prototype')} /></label>
            {err && <p role="alert" className="text-lg font-semibold text-[#c8102e]">{err}</p>}
            <button className={`${gold} w-full`}>{joining ? L('開戶口', 'Create account') : L('登入', 'Log in')}</button>
            <button type="button" className="text-lg underline underline-offset-4 text-zinc-200 py-2" onClick={() => { setJoining(!joining); setErr(''); }}>{joining ? L('已經有戶口？登入', 'Have an account? Log in') : L('未有戶口？開一個', 'No account yet? Register')}</button>
          </form>
        ) : tab === 'nights' ? (form ? (
          <form onSubmit={saveNight} noValidate className={`${card} max-w-2xl mx-auto p-6 sm:p-8 space-y-5`}>
            <h2 className="text-2xl font-bold text-black">{form === 'new' ? L('開新牌局', 'New game night') : L('更改牌局', 'Edit game night')}</h2>
            <div className="grid sm:grid-cols-2 gap-4">
              <label className="block text-lg font-semibold space-y-2"><span>{L('牌局名', 'Name')}</span><input name="title" className={input} defaultValue={form === 'new' ? '' : form.title} maxLength={40} /></label>
              <label className="block text-lg font-semibold space-y-2"><span>{L('日期', 'Date')}</span><input name="date" type="date" style={{ colorScheme: 'light' }} className={input} defaultValue={form === 'new' ? iso(0) : form.date} /></label>
              {[0, 1, 2, 3].map(i => (
                <label key={i} className="block text-lg font-semibold space-y-2"><span className="flex items-center gap-2">{<TileVisual tileId={['east', 'south', 'west', 'north'][i]} w={36} />}{i === 0 && L('起莊', 'First dealer')}</span><input name={`p${i}`} className={input} defaultValue={form === 'new' ? 'ABCD'[i] : form.players[i].name} maxLength={12} /></label>
              ))}
            </div>
            {err && <p role="alert" className="text-lg font-semibold text-[#c8102e]">{err}</p>}
            <div className="flex flex-wrap gap-3 justify-end pt-2"><button type="button" className={quiet} onClick={() => go('nights')}>{L('取消', 'Cancel')}</button><button className={gold}>{L('儲存', 'Save')}</button></div>
          </form>
        ) : (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <h2 className="text-2xl font-bold text-black flex items-center gap-2"><CalendarDays />{L('牌局', 'Game nights')}</h2>
              {host && <button className={gold} onClick={() => { setMsg(null); setErr(''); setForm('new'); }}><Plus size={18} />{L('開新牌局', 'New game night')}</button>}
            </div>
            {!nights.length && <div className={`${card} py-16 text-center`}>{L('未有牌局，開返局啦！', 'No game nights yet.')}</div>}
            <div className="grid md:grid-cols-2 gap-4">
              {nights.map(n => (
                <div key={n.id} className={`${card} p-5 space-y-4`}>
                  <div className="flex justify-between gap-4 border-b-2 border-black pb-3">
                    <div><h3 className="text-2xl font-bold text-black">{n.title}</h3><p className="text-lg">{new Date(n.date + 'T12:00').toLocaleDateString(zh ? 'zh-HK' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric' })}</p></div>
                  </div>
                  <div className="flex flex-wrap gap-2 justify-end">
                    {host && <button className={quiet} aria-label={L('刪除牌局', 'Delete game night')} onClick={() => setAsk({ title: L('刪除？', 'Delete this night?'), body: L(`${n.title}，${n.ledger.length} 鋪牌`, `${n.title} and its ${n.ledger.length} hands`), yes: () => { setNights(list => list.filter(x => x.id !== n.id)); go('nights', L('牌局已刪除。', 'Game night deleted.')); } })}><Trash2 size={16} /></button>}
                    {host && <button className={quiet} aria-label={L('更改牌局', 'Edit game night')} onClick={() => { setMsg(null); setErr(''); setForm(n); }}><Pencil size={16} /></button>}
                    <button className={gold} onClick={() => { setNightId(n.id); go('parlour'); }}>{L('開', 'Open')}</button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )) : !session ? none : tab === 'parlour' ? (
          <Table key={session.id} session={session} save={save} host={host} L={L} onScore={() => go('calculator')} />
        ) : tab === 'ledger' ? (
          <Ledger session={session} host={host} L={L} zh={zh}
            onEdit={r => { go('calculator'); setEditing(r); }}
            onDelete={r => setAsk({ title: L('刪除？', 'Delete this hand?'), body: `${session.players.find(p => p.id === r.winnerId)?.name}, ${r.fan} ${L('番', 'fan')}`, yes: () => {
              const ledger = session.ledger.filter(x => x.id !== r.id);
              // Deleting the latest hand also puts the deal back to where it was
              if (r.id === session.ledger[0].id) {
                const stop = ledger.findIndex(x => x.winnerId !== session.players[r.dealerIndex].id);
                save({ ...session, ledger, dealerIndex: r.dealerIndex, consecutiveDealerWins: stop < 0 ? ledger.length : stop });
              } else save({ ...session, ledger });
              go('ledger', L('刪除咗', 'Deleted'));
            } })}
          />
        ) : !host ? none : (
          <Score key={session.id + (editing?.id || '')} session={session} editing={editing} L={L} zh={zh}
            onCancel={() => go(editing ? 'ledger' : 'parlour')}
            onDone={(s, r) => { save(s); go('parlour', L(`記低咗：${session.players.find(p => p.id === r.winnerId)?.name} ${r.fan} 番`, `Saved: ${session.players.find(p => p.id === r.winnerId)?.name}, ${r.fan} fan`)); }}
          />
        )}
      </main>

      {ask && (
        <div role="dialog" aria-modal="true" aria-labelledby="ask-title" className="fixed inset-0 z-[60] flex items-center justify-center bg-black/80 p-4">
          <div className={`${card} w-full max-w-md p-6 space-y-4`}>
            <h3 id="ask-title" className="text-xl font-bold text-black">{ask.title}</h3>
            <p className="text-sm text-zinc-200 leading-relaxed">{ask.body}</p>
            <div className="flex gap-3 justify-end pt-2">
              <button autoFocus className={quiet} onClick={() => setAsk(null)}>{L('取消', 'Cancel')}</button>
              <button id="ask-yes" className="px-6 min-h-14 rounded-2xl bg-[#c8102e] text-white text-lg font-bold hover:brightness-125" onClick={() => { ask.yes(); setAsk(null); }}>{L('刪除', 'Delete')}</button>
            </div>
          </div>
        </div>
      )}

      <nav id="bottom-navigation-bar" aria-label={L('主目錄', 'Main')} className="fixed bottom-0 left-0 right-0 z-50 border-t-2 border-black bg-white py-2 px-2">
        <div className="max-w-lg mx-auto grid grid-cols-4 gap-1">
          {tabs.map(({ id, icon: Icon, zh: a, en }) => {
            const active = tab === id || (id === 'parlour' && tab === 'calculator');
            return (
              <button key={id} id={`nav-tab-${id}`} aria-current={active ? 'page' : undefined} onClick={() => go(id)}
                className={`flex flex-col items-center justify-center py-1.5 rounded-2xl ${active ? 'bg-[#0a6b43] text-white font-bold' : 'text-black font-bold'}`}>
                <Icon size={32} />
                <span className="text-lg mt-0.5 block tracking-tight">{L(a, en)}</span>
              </button>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
