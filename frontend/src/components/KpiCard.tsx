import type { ReactNode } from 'react'

interface KpiCardProps {
  title: string
  value: string
  subtitle?: string
  badge?: string
  badgeTone?: 'emerald' | 'amber' | 'rose' | 'indigo' | 'slate'
  icon?: ReactNode
  note?: string
}

const TONE_MAP = {
  emerald: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  amber: 'bg-amber-50 text-amber-700 border-amber-200',
  rose: 'bg-rose-50 text-rose-700 border-rose-200',
  indigo: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  slate: 'bg-slate-100 text-slate-700 border-slate-200',
}

export function KpiCard({
  title,
  value,
  subtitle,
  badge,
  badgeTone = 'slate',
  icon,
  note,
}: KpiCardProps) {
  return (
    <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-xs hover:shadow-md transition-shadow flex flex-col justify-between gap-3">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          {title}
        </span>
        {icon && (
          <div className="p-2 rounded-xl bg-slate-50 text-slate-600 border border-slate-100 shrink-0">
            {icon}
          </div>
        )}
      </div>

      <div>
        <div className="text-2xl md:text-[28px] font-bold tracking-tight text-slate-900 tabular-nums leading-tight">
          {value}
        </div>
        {subtitle && <p className="text-xs text-slate-600 mt-1">{subtitle}</p>}
      </div>

      {(badge || note) && (
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100">
          {badge && (
            <span
              className={`inline-flex items-center px-2 py-0.5 text-[11px] font-medium rounded-full border ${TONE_MAP[badgeTone]}`}
            >
              {badge}
            </span>
          )}
          {note && <span className="text-[11px] text-slate-400">{note}</span>}
        </div>
      )}
    </div>
  )
}
