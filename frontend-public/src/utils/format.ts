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

export function fmtPct(val: number | null | undefined, decimals = 1, signed = false): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  const sign = signed && val > 0 ? '+' : ''
  return `${sign}${fmtNum(val, decimals)}%`
}

export function fmtKeluarga(thousandVal: number | null | undefined): string {
  if (thousandVal === null || thousandVal === undefined || Number.isNaN(thousandVal)) return '—'
  if (thousandVal >= 1000) {
    return `${fmtNum(thousandVal / 1000, 2)} juta keluarga`
  }
  return `${fmtInt(thousandVal)} ribu keluarga`
}

export function fmtHouseholds(thousandVal: number | null | undefined): string {
  return fmtKeluarga(thousandVal)
}

export function fmtDari100(pct: number | null | undefined): string {
  if (pct === null || pct === undefined || Number.isNaN(pct)) return '—'
  const rounded = Math.round(pct)
  return `${rounded} dari 100 keluarga`
}

export function fmtPeriodIndo(period: string | null | undefined): string {
  if (!period) return '—'
  const m = /^(\d{4})Q([1-4])$/.exec(period)
  if (!m) return period
  const qMap: Record<string, string> = {
    '1': 'Triwulan 1',
    '2': 'Triwulan 2',
    '3': 'Triwulan 3',
    '4': 'Triwulan 4',
  }
  return `${qMap[m[2]]} ${m[1]}`
}

export function fmtPeriodShort(period: string | null | undefined): string {
  if (!period) return '—'
  const m = /^(\d{4})Q([1-4])$/.exec(period)
  if (!m) return period
  return `TW${m[2]} ${m[1]}`
}

export function fmtRupiahJuta(juta: number): string {
  if (juta >= 1000) {
    return `Rp ${fmtNum(juta / 1000, 2)} miliar`
  }
  return `Rp ${fmtInt(juta)} juta`
}

export function titleCaseRegion(raw: string | null | undefined): string {
  if (!raw) return '—'
  const upperKeep = new Set(['DKI', 'DI', 'DIY', 'NTB', 'NTT', 'BI', 'BPS'])
  return raw
    .split(/\s+/)
    .map((word) => {
      const clean = word.replace(/[^A-Za-z]/g, '').toUpperCase()
      if (upperKeep.has(clean)) return word.toUpperCase()
      return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase()
    })
    .join(' ')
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

export function buildingTypeLabel(bt: string): string {
  switch (bt) {
    case 'TOTAL':
      return 'Semua Tipe Rumah'
    case 'KECIL':
      return 'Rumah Kecil (Tipe ≤36)'
    case 'MENENGAH':
      return 'Rumah Menengah (Tipe 36–70)'
    case 'BESAR':
      return 'Rumah Besar (Tipe >70)'
    default:
      return bt
  }
}

export function describeYoYSpeed(yoyPct: number): {
  label: string
  tone: 'emerald' | 'blue' | 'amber' | 'rose'
} {
  if (yoyPct >= 2.5) return { label: 'Naik Cukup Cepat', tone: 'rose' }
  if (yoyPct >= 1.2) return { label: 'Naik Sedang', tone: 'amber' }
  if (yoyPct >= 0.2) return { label: 'Naik Pelan & Stabil', tone: 'blue' }
  return { label: 'Sangat Stabil', tone: 'emerald' }
}

export const PUBLIC_QUADRANT_META: Record<
  string,
  {
    title: string
    shortTitle: string
    summary: string
    actionHint: string
    badgeClass: string
    cardClass: string
    dotColor: string
  }
> = {
  Q1_Tekanan_Ganda: {
    title: 'Perlu Perhatian Ganda',
    shortTitle: 'Perhatian Ganda',
    summary: 'Banyak warga belum punya rumah sendiri DAN banyak rumah yang belum layak huni.',
    actionHint: 'Butuh bantuan beli rumah (KPR/subsidi) sekaligus program renovasi rumah.',
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
    cardClass: 'bg-rose-50/70 border-rose-200',
    dotColor: '#e11d48',
  },
  Q2_Tekanan_Kepemilikan_Urban: {
    title: 'Fokus Bantu Beli Rumah',
    shortTitle: 'Bantu Beli Rumah',
    summary: 'Rumah di daerah ini mayoritas layak, tetapi banyak warga masih mengontrak atau menumpang.',
    actionHint: 'Cocok untuk program subsidi cicilan, rumah susun terjangkau, dan sewa layak.',
    badgeClass: 'bg-amber-50 text-amber-800 border-amber-200',
    cardClass: 'bg-amber-50/70 border-amber-200',
    dotColor: '#d97706',
  },
  Q3_Tekanan_Kualitas_Hunian: {
    title: 'Fokus Perbaikan Rumah',
    shortTitle: 'Perbaikan Rumah',
    summary: 'Mayoritas warga sudah punya rumah sendiri, tetapi kondisi fisik, air, atau sanitasinya belum layak.',
    actionHint: 'Cocok untuk program bedah rumah (BSPS), perbaikan sanitasi, dan akses air bersih.',
    badgeClass: 'bg-sky-50 text-sky-800 border-sky-200',
    cardClass: 'bg-sky-50/70 border-sky-200',
    dotColor: '#0284c7',
  },
  Q4_Relatif_Terkendali: {
    title: 'Relatif Baik',
    shortTitle: 'Relatif Baik',
    summary: 'Persentase masalah kepemilikan dan kelayakan di bawah rata-rata nasional.',
    actionHint: 'Tetap jaga pasokan rumah terjangkau, terutama di kabupaten/kota berpenduduk padat.',
    badgeClass: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    cardClass: 'bg-emerald-50/70 border-emerald-200',
    dotColor: '#059669',
  },
}
