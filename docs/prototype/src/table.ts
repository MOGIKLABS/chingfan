import { MatchSession, Wind } from './types';
const WINDS: Wind[] = ['east', 'south', 'west', 'north'];
export const WIND_ZH = { east: '東', south: '南', west: '西', north: '北' };
// The dealer is always East, and the others follow round the table
export const seatWindFor = (index: number, dealer: number): Wind => WINDS[(index - dealer + 4) % 4];
// Totals are worked out from the hands every time, so an edit or delete corrects them
export const chipsOf = (s: MatchSession, id: string) => s.ledger.reduce((sum, r) => sum + (r.payments[id] || 0), 1000);
