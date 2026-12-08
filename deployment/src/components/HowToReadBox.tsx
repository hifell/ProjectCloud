import { Info } from 'lucide-react'
import type { ReactNode } from 'react'

interface Props {
  title?: string
  children: ReactNode
}

export function HowToReadBox({ title = 'Catatan', children }: Props) {
  return (
    <div className="mt-4 flex items-start gap-3 border-l-4 border-[#2563EB] bg-[#EFF6FF] px-4 py-3 text-sm text-[#1E293B]">
      <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
      <div className="leading-relaxed">
        <span className="font-semibold text-[#1D4ED8]">{title}: </span>
        {children}
      </div>
    </div>
  )
}
