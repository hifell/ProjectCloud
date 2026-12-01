import { useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import { AlertCircle, Search, SlidersHorizontal } from 'lucide-react'
import type { BacklogType, BacklogUnit, DashboardBundle, ProvincePolicyRow } from '../types/housing'
import { fmtHouseholds, fmtNum, fmtPct, fmtRupiahThousand, QUADRANT_META } from '../utils/format'

interface PolicyPageProps {
  bundle: DashboardBundle
}

type ScatterYMetric = 'b1_pct_2026' | 'b2_pct_2026' | 'hunian_layak_pct_2025'
type RegencyMetric = 'backlog_1' | 'backlog_2' | 'luas_lantai_ge7_2' | 'hunian_layak'

export function PolicyPage({ bundle }: PolicyPageProps) {
  const [backlogType, setBacklogType] = useState<BacklogType>('backlog_1')
  const [backlogUnit, setBacklogUnit] = useState<BacklogUnit>('pct')
  const [backlogYear, setBacklogYear] = useState<2026 | 2025>(2026)
  const [scatterY, setScatterY] = useState<ScatterYMetric>('b1_pct_2026')
  const [regencyMetric, setRegencyMetric] = useState<RegencyMetric>('backlog_1')
  const [regencySearch, setRegencySearch] = useState('')

  const policyData = bundle.indicators.policy_quadrants_38_provinces
  const provinces = policyData.province_policy_table
  const medB1 = policyData.thresholds_median_38_provinces.backlog_1_median_pct
  const medB2 = policyData.thresholds_median_38_provinces.backlog_2_median_pct

  // Province backlog ranking (explicitly separated backlog_1 vs backlog_2)
  const provBacklogRanked = useMemo(() => {
    const rows = bundle.fallback.backlog_province.filter(
      (r) => r.observation_year === backlogYear && r.backlog_type === backlogType,
    )
    return [...rows]
      .sort((a, b) =>
        backlogUnit === 'pct'
          ? b.backlog_pct - a.backlog_pct
          : b.backlog_households_thousand - a.backlog_households_thousand,
      )
      .slice(0, 15)
  }, [bundle, backlogYear, backlogType, backlogUnit])

  // Ownership 2023 (34 provinces)
  const ownership2023 = useMemo(() => {
    const rent = bundle.fallback.socio_province.filter(
      (r) =>
        r.panel_id === 'ownership_share' &&
        r.geography_level === 'province' &&
        r.indicator_subcategory === 'Sewa/Kontrak',
    )
    const ownMap = new Map(
      bundle.fallback.socio_province
        .filter(
          (r) =>
            r.panel_id === 'ownership_share' &&
            r.geography_level === 'province' &&
            r.indicator_subcategory === 'Milik Sendiri',
        )
        .map((r) => [r.geography_code, r.value]),
    )
    return rent
      .map((r) => ({
        geography_name: r.geography_name,
        sewa_pct: r.value,
        milik_pct: ownMap.get(r.geography_code) ?? 0,
      }))
      .sort((a, b) => b.sewa_pct - a.sewa_pct)
      .slice(0, 12)
  }, [bundle])

  // Regency table (514 kab/kota)
  const regencyRows = useMemo(() => {
    const q = regencySearch.trim().toLowerCase()
    if (regencyMetric === 'backlog_1' || regencyMetric === 'backlog_2') {
      return bundle.fallback.backlog_regency_2026
        .filter((r) => r.backlog_type === regencyMetric)
        .filter((r) => !q || r.geography_name.toLowerCase().includes(q))
        .sort((a, b) => (b.backlog_pct ?? -1) - (a.backlog_pct ?? -1))
        .slice(0, 60)
        .map((r) => ({
          code: r.geography_code ?? 'NULL',
          name: r.geography_name,
          valPct: r.backlog_pct,
          valHh: r.backlog_households_thousand,
          missing: r.is_source_value_missing,
          qc: r.qc_flag,
        }))
    }
    return bundle.fallback.condition_regency
      .filter((r) => r.indicator_code === regencyMetric)
      .filter((r) => !q || r.geography_name.toLowerCase().includes(q))
      .sort((a, b) => a.value - b.value)
      .slice(0, 60)
      .map((r) => ({
        code: r.geography_code ?? 'NULL',
        name: r.geography_name,
        valPct: r.value,
        valHh: null as number | null,
        missing: false,
        qc: 'ok',
      }))
  }, [bundle, regencyMetric, regencySearch])

  const scatterMeta: Record<ScatterYMetric, { label: string; r: string; note: string }> = {
    b1_pct_2026: {
      label: 'Backlog 1 (%, 2026)',
      r: '+0,614',
      note: 'Korelasi positif kuat: provinsi urban berpengeluaran tinggi menghadapi tekanan kepemilikan rumah lebih berat.',
    },
    b2_pct_2026: {
      label: 'Backlog 2 (%, 2026)',
      r: '-0,491',
      note: 'Korelasi negatif: provinsi berpengeluaran per kapita lebih rendah cenderung memiliki proporsi rumah tidak layak huni lebih tinggi.',
    },
    hunian_layak_pct_2025: {
      label: 'Hunian Layak (%, 2025)',
      r: '+0,278',
      note: 'Korelasi positif moderat; outlier utama DKI Jakarta (pengeluaran tertinggi Rp 21.431 rb, namun hunian layak 37,71%).',
    },
  }

  return (
    <div className="space-y-6">
      {/* Semantic Guardrail Banner */}
      <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 flex items-start gap-3 text-xs text-amber-900">
        <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
        <div>
          <span className="font-bold">Aturan Kepatuhan Policy Intelligence:</span>{' '}
          <code>backlog_1</code> (bukan milik sendiri) dan <code>backlog_2</code> (rumah tidak
          layak huni) <strong>tidak pernah dijumlahkan</strong>. Cakupan kab/kota 2026:{' '}
          <strong>496/514 valid + 18 NULL</strong> untuk <code>backlog_1</code> (NULL bukan 0),{' '}
          <strong>514/514 valid</strong> untuk <code>backlog_2</code>. Panel sosioekonomi
          (Pengeluaran 2026 vs Kepemilikan 2023) dipisah secara eksplisit.
        </div>
      </div>

      {/* Quadrant Matrix 38 Provinces */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
        <div className="mb-4">
          <h2 className="text-base font-bold text-slate-900">
            Matriks 4 Kuadran Kebijakan Hunian — 38 Provinsi (Tahun 2026)
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Pemetaan dua dimensi terpisah: Backlog 1 (sumbu X, median {fmtPct(medB1, 2)}) vs Backlog
            2 (sumbu Y, median {fmtPct(medB2, 2)}) tanpa menjumlahkan keduanya.
          </p>
        </div>

        {/* 4 Quadrant Summary Badges */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-5">
          {Object.entries(QUADRANT_META).map(([key, meta]) => {
            const count = policyData.quadrant_summary[key]?.count ?? 0
            return (
              <div key={key} className={`rounded-xl border p-3 ${meta.bg} ${meta.border}`}>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold">{meta.label}</span>
                  <span className="text-sm font-extrabold tabular-nums">{count}</span>
                </div>
                <p className="text-[11px] opacity-85 mt-1 leading-snug">{meta.desc}</p>
              </div>
            )
          })}
        </div>

        <div className="h-[340px]">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 16, right: 24, bottom: 20, left: 6 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                type="number"
                dataKey="b1_pct_2026"
                name="Backlog 1 (2026)"
                unit="%"
                tick={{ fontSize: 11, fill: '#64748b' }}
                label={{
                  value: 'Backlog 1 — Bukan Milik Sendiri (%, 2026)',
                  position: 'insideBottom',
                  offset: -10,
                  fontSize: 11,
                  fill: '#475569',
                }}
              />
              <YAxis
                type="number"
                dataKey="b2_pct_2026"
                name="Backlog 2 (2026)"
                unit="%"
                tick={{ fontSize: 11, fill: '#64748b' }}
                label={{
                  value: 'Backlog 2 — Tidak Layak Huni (%, 2026)',
                  angle: -90,
                  position: 'insideLeft',
                  fontSize: 11,
                  fill: '#475569',
                }}
              />
              <ZAxis type="number" dataKey="b2_hh_k_2026" range={[60, 420]} />
              <ReferenceLine
                x={medB1}
                stroke="#64748b"
                strokeDasharray="4 4"
                label={{ value: `Median B1 (${medB1}%)`, position: 'top', fontSize: 10, fill: '#475569' }}
              />
              <ReferenceLine
                y={medB2}
                stroke="#64748b"
                strokeDasharray="4 4"
                label={{ value: `Median B2 (${medB2}%)`, position: 'right', fontSize: 10, fill: '#475569' }}
              />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                content={({ active, payload }) => {
                  if (!active || !payload?.length) return null
                  const p = payload[0].payload as ProvincePolicyRow
                  const qm = QUADRANT_META[p.policy_quadrant]
                  return (
                    <div className="bg-slate-900 text-white rounded-xl p-3 shadow-xl text-xs space-y-1 max-w-xs">
                      <div className="font-bold text-sm">{p.geography_name}</div>
                      <div className="text-[11px] text-indigo-300 font-semibold">{qm?.label}</div>
                      <div className="pt-1 border-t border-slate-700 space-y-0.5 tabular-nums">
                        <div>
                          Backlog 1 (2026): <strong>{fmtPct(p.b1_pct_2026, 2)}</strong> (
                          {fmtHouseholds(p.b1_hh_k_2026)})
                        </div>
                        <div>
                          Backlog 2 (2026): <strong>{fmtPct(p.b2_pct_2026, 2)}</strong> (
                          {fmtHouseholds(p.b2_hh_k_2026)})
                        </div>
                        <div>Hunian Layak (2025): {fmtPct(p.hunian_layak_pct_2025, 2)}</div>
                        <div>
                          Pengeluaran/Kapita (2026): {fmtRupiahThousand(p.exp_per_capita_k_2026)}
                        </div>
                        <div>Proyek Tapera Tercatat: {p.supply_projects_recorded} proyek</div>
                      </div>
                    </div>
                  )
                }}
              />
              <Scatter data={provinces}>
                {provinces.map((entry) => (
                  <Cell
                    key={entry.geography_code}
                    fill={QUADRANT_META[entry.policy_quadrant]?.color ?? '#4f46e5'}
                    fillOpacity={0.82}
                  />
                ))}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Backlog Ranking (Separated by Type & Unit Toggle) + Socioeconomic Scatter */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Backlog Province Top 15 */}
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <div className="flex flex-col gap-3 mb-4">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Top 15 Provinsi — {backlogType === 'backlog_1' ? 'Backlog 1 (Kepemilikan)' : 'Backlog 2 (Kelayakan)'} ({backlogYear})
              </h3>
              <p className="text-xs text-slate-500">
                Bandingkan persentase (%) vs volume absolut (Ribu Rumah Tangga) secara terpisah
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <div className="inline-flex rounded-lg bg-slate-100 p-0.5">
                {(['backlog_1', 'backlog_2'] as BacklogType[]).map((bt) => (
                  <button
                    key={bt}
                    onClick={() => setBacklogType(bt)}
                    className={`px-2.5 py-1 rounded-md font-semibold cursor-pointer ${
                      backlogType === bt ? 'bg-white text-indigo-700 shadow-xs' : 'text-slate-600'
                    }`}
                  >
                    {bt === 'backlog_1' ? 'Backlog 1' : 'Backlog 2'}
                  </button>
                ))}
              </div>
              <div className="inline-flex rounded-lg bg-slate-100 p-0.5">
                {(['pct', 'households'] as BacklogUnit[]).map((u) => (
                  <button
                    key={u}
                    onClick={() => setBacklogUnit(u)}
                    className={`px-2.5 py-1 rounded-md font-medium cursor-pointer ${
                      backlogUnit === u ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
                    }`}
                  >
                    {u === 'pct' ? 'Persen (%)' : 'Ribu RT'}
                  </button>
                ))}
              </div>
              <div className="inline-flex rounded-lg bg-slate-100 p-0.5">
                {([2026, 2025] as const).map((y) => (
                  <button
                    key={y}
                    onClick={() => setBacklogYear(y)}
                    className={`px-2.5 py-1 rounded-md font-medium cursor-pointer ${
                      backlogYear === y ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
                    }`}
                  >
                    {y}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="h-[340px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={provBacklogRanked}
                layout="vertical"
                margin={{ top: 0, right: 20, left: 6, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                <XAxis
                  type="number"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  tickFormatter={(v) => (backlogUnit === 'pct' ? `${v}%` : `${v}`)}
                />
                <YAxis
                  type="category"
                  dataKey="geography_name"
                  width={126}
                  tick={{ fontSize: 11, fill: '#334155' }}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(v: number) => [
                    backlogUnit === 'pct' ? fmtPct(v, 2) : fmtHouseholds(v),
                    backlogType === 'backlog_1' ? 'Backlog 1' : 'Backlog 2',
                  ]}
                  contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
                />
                <Bar
                  dataKey={backlogUnit === 'pct' ? 'backlog_pct' : 'backlog_households_thousand'}
                  fill={backlogType === 'backlog_1' ? '#d97706' : '#e11d48'}
                  radius={[0, 5, 5, 0]}
                  barSize={15}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Cross-Indicator Scatter: Expenditure 2026 vs Backlog / Condition */}
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Daya Beli (2026) vs {scatterMeta[scatterY].label}
              </h3>
              <p className="text-xs text-slate-500">
                38 Provinsi · Korelasi Pearson <strong>r = {scatterMeta[scatterY].r}</strong>
              </p>
            </div>
            <select
              value={scatterY}
              onChange={(e) => setScatterY(e.target.value as ScatterYMetric)}
              className="text-xs font-medium bg-slate-50 border border-slate-200 rounded-xl px-2.5 py-1.5 text-slate-700"
              aria-label="Pilih sumbu Y analisis lintas indikator"
            >
              <option value="b1_pct_2026">Backlog 1 (%, 2026)</option>
              <option value="b2_pct_2026">Backlog 2 (%, 2026)</option>
              <option value="hunian_layak_pct_2025">Hunian Layak (%, 2025)</option>
            </select>
          </div>

          <div className="h-[295px]">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  type="number"
                  dataKey="exp_per_capita_k_2026"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  label={{
                    value: 'Pengeluaran per Kapita 2026 (Ribu Rp/orang/thn)',
                    position: 'insideBottom',
                    offset: -10,
                    fontSize: 11,
                    fill: '#475569',
                  }}
                />
                <YAxis
                  type="number"
                  dataKey={scatterY}
                  unit="%"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  width={44}
                />
                <Tooltip
                  content={({ active, payload }) => {
                    if (!active || !payload?.length) return null
                    const p = payload[0].payload as ProvincePolicyRow
                    return (
                      <div className="bg-slate-900 text-white rounded-xl p-2.5 text-xs space-y-0.5">
                        <div className="font-bold">{p.geography_name}</div>
                        <div>Pengeluaran (2026): {fmtRupiahThousand(p.exp_per_capita_k_2026)}</div>
                        <div>
                          {scatterMeta[scatterY].label}: <strong>{fmtPct(p[scatterY], 2)}</strong>
                        </div>
                      </div>
                    )
                  }}
                />
                <Scatter data={provinces} fill="#4f46e5" fillOpacity={0.8} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-600 bg-slate-50 border border-slate-100 rounded-xl px-3 py-2 mt-2">
            {scatterMeta[scatterY].note}
          </p>
        </div>
      </div>

      {/* Ownership 2023 Panel (Explicitly Separate Year!) + Regency Drilldown */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs">
          <div className="mb-3">
            <div className="inline-flex items-center px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 text-[10px] font-bold uppercase tracking-wider mb-1">
              Panel Terpisah · Tahun 2023 · 34 Provinsi
            </div>
            <h3 className="text-sm font-bold text-slate-900">
              Top 12 Provinsi dengan Proporsi Sewa/Kontrak Tertinggi (2023)
            </h3>
            <p className="text-xs text-slate-500">
              BPS `ownership_share` (2023) — tidak digabung dengan panel Pengeluaran 2026
            </p>
          </div>
          <div className="h-[310px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={ownership2023}
                layout="vertical"
                margin={{ top: 0, right: 20, left: 6, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                <XAxis type="number" tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="geography_name"
                  width={130}
                  tick={{ fontSize: 11, fill: '#334155' }}
                  tickLine={false}
                />
                <Tooltip
                  formatter={(v: number) => [fmtPct(v, 2), 'Sewa/Kontrak (2023)']}
                  contentStyle={{ borderRadius: '10px', fontSize: '12px' }}
                />
                <Bar dataKey="sewa_pct" fill="#0284c7" radius={[0, 5, 5, 0]} barSize={15} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Regency Explorer (514 Kab/Kota) */}
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs flex flex-col">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Eksplorasi 514 Kabupaten/Kota
              </h3>
              <p className="text-xs text-slate-500">
                {regencyMetric === 'backlog_1'
                  ? 'Backlog 1 (2026) · 496/514 valid, 18 NULL (diurutkan tertinggi)'
                  : regencyMetric === 'backlog_2'
                    ? 'Backlog 2 (2026) · 514/514 valid (diurutkan tertinggi)'
                    : regencyMetric === 'luas_lantai_ge7_2'
                      ? 'Luas Lantai ≥ 7,2 m² (2025) · diurutkan terendah (prioritas)'
                      : 'Hunian Layak (2025) · diurutkan terendah (prioritas)'}
              </p>
            </div>
            <div className="flex items-center gap-1.5">
              <SlidersHorizontal className="w-3.5 h-3.5 text-slate-400" />
              <select
                value={regencyMetric}
                onChange={(e) => setRegencyMetric(e.target.value as RegencyMetric)}
                className="text-xs font-medium bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5 text-slate-700"
                aria-label="Pilih indikator kabupaten/kota"
              >
                <option value="backlog_1">Backlog 1 (2026)</option>
                <option value="backlog_2">Backlog 2 (2026)</option>
                <option value="hunian_layak">Hunian Layak (2025)</option>
                <option value="luas_lantai_ge7_2">Luas Lantai ≥ 7,2 m² (2025)</option>
              </select>
            </div>
          </div>

          <div className="relative mb-3">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={regencySearch}
              onChange={(e) => setRegencySearch(e.target.value)}
              placeholder="Cari kabupaten/kota (mis. Bandung, Bogor, Nduga, Bukittinggi)..."
              className="w-full text-xs pl-8 pr-3 py-2 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="overflow-y-auto max-h-[260px] border border-slate-200 rounded-xl">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 text-slate-600 sticky top-0 border-b border-slate-200">
                <tr>
                  <th className="px-3 py-2 font-semibold">Kode</th>
                  <th className="px-3 py-2 font-semibold">Kabupaten / Kota</th>
                  <th className="px-3 py-2 font-semibold text-right">Nilai (%)</th>
                  {(regencyMetric === 'backlog_1' || regencyMetric === 'backlog_2') && (
                    <th className="px-3 py-2 font-semibold text-right">Volume</th>
                  )}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {regencyRows.map((r, i) => (
                  <tr key={`${r.code}-${r.name}-${i}`} className="hover:bg-slate-50">
                    <td className="px-3 py-1.5 font-mono text-[11px] text-slate-500">{r.code}</td>
                    <td className="px-3 py-1.5 font-medium text-slate-800">{r.name}</td>
                    <td className="px-3 py-1.5 text-right tabular-nums font-semibold">
                      {r.missing ? (
                        <span className="text-amber-600 font-normal">NULL (Sumber NA)</span>
                      ) : (
                        fmtPct(r.valPct, 2)
                      )}
                    </td>
                    {(regencyMetric === 'backlog_1' || regencyMetric === 'backlog_2') && (
                      <td className="px-3 py-1.5 text-right tabular-nums text-slate-600">
                        {r.missing ? '—' : fmtNum(r.valHh, 2) + ' rb'}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
