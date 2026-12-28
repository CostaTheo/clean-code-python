// Numbers as they are written on the road: 950, 12.3K, 4.6M, and on up without end.

const UNITS = [[1e12, 'T'], [1e9, 'B'], [1e6, 'M'], [1e3, 'K']];

export function brief(n) {
  const v = Math.ceil(n);
  if (v < 10000) return String(v);
  if (v === Infinity) return '∞';
  if (v >= 1e15) return v.toExponential(1).replace('.0', '').replace('e+', 'E');
  const [size, mark] = UNITS.find(([size]) => v >= size * 0.99995);
  return (v / size).toFixed(1).replace('.0', '') + mark;
}

// The same with every digit, for panels, where there is room for nine of them.
export const full = n => (n < 1e9 ? n.toLocaleString('en-AU') : brief(n));

// Reads what someone typed: "1,500", "20k", "3.5 million", "∞". Null if it is not a number.
export function parse(text) {
  const t = String(text).trim().toLowerCase().replace(/[\s,_]/g, '');
  if (/^(∞|inf(inity)?|infinite|unlimited|max)$/.test(t)) return Infinity;
  const m = t.match(/^(\d*\.?\d+(?:e\+?\d+)?)(k|thousand|m|mil|million|b|bn|billion|t|tn|trillion)?$/);
  if (!m) return null;
  const size = { k: 1e3, t: 1e12, m: 1e6, b: 1e9 }[m[2] === 'thousand' ? 'k' : m[2]?.[0]] || 1;
  return Math.floor(Number(m[1]) * size + 1e-6);
}
