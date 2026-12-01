export function fmtNum(val: number | null | undefined, decimals = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  return val.toLocaleString('id-ID', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

export function fmtInt(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  return Math.round(val).toLocaleString('id-ID')
}

export function fmtPct(val: number | null | undefined, decimals = 2, signed = false): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  const sign = signed && val > 0 ? '+' : ''
  return `${sign}${fmtNum(val, decimals)}%`
}

export function fmtHouseholds(thousandVal: number | null | undefined): string {
  if (thousandVal === null || thousandVal === undefined || Number.isNaN(thousandVal)) return '—'
  if (thousandVal >= 1000) {
    return `${fmtNum(thousandVal / 1000, 2)} Juta RT`
  }
  return `${fmtNum(thousandVal, 2)} Ribu RT`
}

export function fmtRupiahThousand(thousandVal: number | null | undefined): string {
  if (thousandVal === null || thousandVal === undefined || Number.isNaN(thousandVal)) return '—'
  return `Rp ${fmtInt(thousandVal)} rb`
}

export function nextQuarters(lastPeriod: string, steps: number): string[] {
  const match = /^(\d{4})Q([1-4])$/.exec(lastPeriod)
  if (!match) return []
  let year = Number(match[1])
  let q = Number(match[2])
  const out: string[] = []
  for (let i = 0; i < steps; i++) {
    q += 1
    if (q > 4) {
      q = 1
      year += 1
    }
    out.push(`${year}Q${q}`)
  }
  return out
}

export const QUADRANT_META: Record<
  string,
  { label: string; short: string; color: string; bg: string; border: string; desc: string }
> = {
  Q1_Tekanan_Ganda: {
    label: 'Q1 — Tekanan Ganda',
    short: 'Tekanan Ganda',
    color: '#dc2626',
    bg: 'bg-rose-50 text-rose-700',
    border: 'border-rose-200',
    desc: 'Backlog kepemilikan (1) & ketidaklayakan (2) sama-sama di atas median nasional.',
  },
  Q2_Tekanan_Kepemilikan_Urban: {
    label: 'Q2 — Tekanan Kepemilikan Urban',
    short: 'Kepemilikan Urban',
    color: '#d97706',
    bg: 'bg-amber-50 text-amber-700',
    border: 'border-amber-200',
    desc: 'Backlog 1 tinggi (tekanan keterjangkauan/urban), namun kualitas hunian relatif baik.',
  },
  Q3_Tekanan_Kualitas_Hunian: {
    label: 'Q3 — Tekanan Kualitas Hunian',
    short: 'Kualitas Hunian',
    color: '#7c3aed',
    bg: 'bg-violet-50 text-violet-700',
    border: 'border-violet-200',
    desc: 'Kepemilikan rumah tinggi, namun proporsi rumah tidak layak huni (Backlog 2) tinggi.',
  },
  Q4_Relatif_Terkendali: {
    label: 'Q4 — Relatif Terkendali',
    short: 'Relatif Terkendali',
    color: '#059669',
    bg: 'bg-emerald-50 text-emerald-700',
    border: 'border-emerald-200',
    desc: 'Kedua rasio backlog di bawah median 38 provinsi (tetap pantau volume absolut).',
  },
}
