import { Info } from 'lucide-react'
import type { ReactNode } from 'react'

interface Props {
  title?: string
  children: ReactNode
}

export function HowToReadBox({ title = 'Cara Membaca Grafik Ini', children }: Props) {
  return (
    <div className="mt-4 flex items-start gap-3 rounded-xl border border-blue-100 bg-blue-50/60 px-4 py-3 text-sm text-slate-700">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
      <div className="leading-relaxed">
        <span className="font-semibold text-blue-950">{title}: </span>
        {children}
      </div>
    </div>
  )
}
