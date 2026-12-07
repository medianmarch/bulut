import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  Download,
  Printer,
  Mountain,
  Gauge,
  Zap,
  ArrowDownToLine,
  Clock,
  Thermometer,
  AlertTriangle,
  CheckCircle2,
  MapPin,
  Server,
} from 'lucide-react'
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ReferenceDot,
  ScatterChart,
  Scatter,
  ZAxis,
} from 'recharts'
import { api } from '../api/client'
import type { FlightDetail } from '../types'

const PHASE_LABELS: Record<string, { label: string; color: string }> = {
  PAD_IDLE: { label: 'Rampa Bekleme', color: 'bg-slate-600' },
  POWERED_ASCENT: { label: 'İtkili Tırmanış', color: 'bg-sky-500' },
  COASTING: { label: 'Süzülme (Motor Sonu)', color: 'bg-indigo-500' },
  APOGEE: { label: 'Tepe Noktası (Apogee)', color: 'bg-emerald-500' },
  DESCENT: { label: 'Paraşüt / Alçalma', color: 'bg-amber-500' },
  LANDED: { label: 'İniş Tamamlandı', color: 'bg-teal-600' },
  FLIGHT: { label: 'Uçuş', color: 'bg-sky-500' },
}

export function FlightReportPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [flight, setFlight] = useState<FlightDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    setLoading(true)
    api
      .getFlight(Number(id))
      .then(setFlight)
      .catch((err) => setError(err instanceof Error ? err.message : 'Rapor yuklenemedi.'))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-300 flex items-center justify-center">
        Uçuş analiz raporu yükleniyor...
      </div>
    )
  }

  if (error || !flight || !flight.metric) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-200 flex flex-col items-center justify-center gap-4 p-6">
        <p className="text-rose-400">{error ?? 'Uçuş metrikleri bulunamadı.'}</p>
        <button
          type="button"
          onClick={() => navigate('/')}
          className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm"
        >
          Panele Dön
        </button>
      </div>
    )
  }

  const m = flight.metric
  const series = m.downsampled_series
  const hasAtmosphere = series.some(
    (pt) => pt.pressure !== undefined || pt.temp !== undefined
  )
  const gpsPoints = m.has_gps
    ? series.filter((pt) => pt.lat !== undefined && pt.lon !== undefined)
    : []

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 pb-14">
      {/* Ust Eylem Cubugu */}
      <header className="no-print border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => navigate('/')}
            className="inline-flex items-center gap-2 text-sm text-slate-300 hover:text-white"
          >
            <ArrowLeft className="w-4 h-4" />
            Uçuş Listesine Dön
          </button>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => api.exportFlightJson(flight.id)}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-700 hover:bg-slate-800 text-xs font-medium text-slate-200"
            >
              <Download className="w-4 h-4 text-sky-400" />
              JSON İndir
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-semibold text-white shadow"
            >
              <Printer className="w-4 h-4" />
              PDF Raporu Yazdır / Kaydet
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
        {/* Rapor Basligi */}
        <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-wider text-sky-400 font-semibold mb-1">
              Uçuş Sonrası Aviyonik Telemetri Raporu
            </p>
            <h1 className="text-2xl font-bold text-white print-text-dark">
              {flight.title}
            </h1>
            <p className="text-xs text-slate-400 print-muted mt-1">
              Dosya: {flight.original_filename} •{' '}
              {flight.vehicle ? `Araç: ${flight.vehicle.name} • ` : ''}
              {flight.row_count.toLocaleString('tr-TR')} satır ({flight.sample_rate_hz} Hz)
            </p>
          </div>
          <div className="text-right text-xs text-slate-400 print-muted space-y-1">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-950 border border-slate-800 text-sky-300 font-mono">
              <Server className="w-3.5 h-3.5" />
              Konteyner: {flight.processed_by_container}
            </div>
            <p>Analiz Süresi: {flight.processing_time_ms.toFixed(1)} ms</p>
          </div>
        </section>

        {/* 6 KPI Karti */}
        <section className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          <div className="print-card bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 print-muted">
              <span>Apogee (AGL)</span>
              <Mountain className="w-4 h-4 text-emerald-400" />
            </div>
            <p className="text-xl font-bold text-emerald-400 mt-1">
              {m.apogee_altitude_m.toFixed(1)} m
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              t = {m.apogee_time_s.toFixed(2)} sn
            </p>
          </div>

          <div className="print-card bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 print-muted">
              <span>Maks. Tırmanış</span>
              <Gauge className="w-4 h-4 text-sky-400" />
            </div>
            <p className="text-xl font-bold text-white print-text-dark mt-1">
              {m.max_velocity_ms.toFixed(1)} m/s
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              {(m.max_velocity_ms * 3.6).toFixed(0)} km/sa
            </p>
          </div>

          <div className="print-card bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 print-muted">
              <span>Maks. İvme</span>
              <Zap className="w-4 h-4 text-amber-400" />
            </div>
            <p className="text-xl font-bold text-white print-text-dark mt-1">
              {m.max_accel_g.toFixed(2)} G
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              Min: {m.min_accel_g.toFixed(2)} G
            </p>
          </div>

          <div className="print-card bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 print-muted">
              <span>Ort. İniş Hızı</span>
              <ArrowDownToLine className="w-4 h-4 text-indigo-400" />
            </div>
            <p className="text-xl font-bold text-white print-text-dark mt-1">
              {m.avg_recovery_descent_ms.toFixed(1)} m/s
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              Pik: {m.max_descent_rate_ms.toFixed(1)} m/s
            </p>
          </div>

          <div className="print-card bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 print-muted">
              <span>Uçuş Süresi</span>
              <Clock className="w-4 h-4 text-cyan-400" />
            </div>
            <p className="text-xl font-bold text-white print-text-dark mt-1">
              {m.flight_duration_s.toFixed(1)} sn
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              ASL Tepe: {m.apogee_asl_m.toFixed(0)} m
            </p>
          </div>

          <div className="print-card bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 print-muted">
              <span>Atmosfer</span>
              <Thermometer className="w-4 h-4 text-rose-400" />
            </div>
            <p className="text-xl font-bold text-white print-text-dark mt-1">
              {m.min_pressure_hpa !== null ? `${m.min_pressure_hpa.toFixed(1)} hPa` : '—'}
            </p>
            <p className="text-[11px] text-slate-500 mt-0.5">
              {m.max_temp_c !== null ? `Maks. Sıcaklık: ${m.max_temp_c.toFixed(1)} °C` : 'Sıcaklık yok'}
            </p>
          </div>
        </section>

        {/* Ucus Fazlari */}
        <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="text-base font-semibold text-white print-text-dark mb-4">
            Otomatik Tespit Edilen Uçuş Fazları
          </h2>

          {flight.phases.length > 0 && (
            <>
              <div className="flex w-full h-4 rounded-full overflow-hidden mb-5 bg-slate-950">
                {flight.phases.map((ph) => {
                  const pct =
                    m.flight_duration_s > 0
                      ? ((ph.end_time_s - ph.start_time_s) / m.flight_duration_s) * 100
                      : 0
                  const info = PHASE_LABELS[ph.phase_name] ?? {
                    label: ph.phase_name,
                    color: 'bg-slate-500',
                  }
                  return (
                    <div
                      key={ph.id}
                      style={{ width: `${Math.max(pct, 2)}%` }}
                      className={`${info.color} border-r border-slate-950/60`}
                      title={`${info.label}: ${ph.start_time_s.toFixed(1)}s - ${ph.end_time_s.toFixed(1)}s`}
                    />
                  )
                })}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {flight.phases.map((ph) => {
                  const info = PHASE_LABELS[ph.phase_name] ?? {
                    label: ph.phase_name,
                    color: 'bg-slate-500',
                  }
                  return (
                    <div
                      key={ph.id}
                      className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 flex items-center gap-3"
                    >
                      <span className={`w-3 h-3 rounded-full shrink-0 ${info.color}`} />
                      <div className="text-xs">
                        <p className="font-semibold text-white print-text-dark">
                          {info.label}
                        </p>
                        <p className="text-slate-400 print-muted">
                          {ph.start_time_s.toFixed(2)}s → {ph.end_time_s.toFixed(2)}s •{' '}
                          {ph.start_alt_m.toFixed(0)}m → {ph.end_alt_m.toFixed(0)}m
                        </p>
                      </div>
                    </div>
                  )
                })}
              </div>
            </>
          )}
        </section>

        {/* Grafik 1: Irtifa - Zaman */}
        <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-white print-text-dark">
                İrtifa - Zaman Profili (Ham vs. Savitzky-Golay Filtreli)
              </h2>
              <p className="text-xs text-slate-400 print-muted">
                Tepe noktası (Apogee): {m.apogee_altitude_m.toFixed(1)} m @{' '}
                {m.apogee_time_s.toFixed(2)} sn
              </p>
            </div>
          </div>
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={series} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis
                  dataKey="t"
                  stroke="#94a3b8"
                  tick={{ fontSize: 11 }}
                  unit=" s"
                />
                <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} unit=" m" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="alt_raw"
                  name="Ham İrtifa (m)"
                  stroke="#64748b"
                  strokeWidth={1.2}
                  dot={false}
                  strokeDasharray="4 4"
                />
                <Line
                  type="monotone"
                  dataKey="alt"
                  name="Filtrelenmiş İrtifa (m)"
                  stroke="#38bdf8"
                  strokeWidth={2.5}
                  dot={false}
                />
                <ReferenceLine
                  x={m.apogee_time_s}
                  stroke="#10b981"
                  strokeDasharray="3 3"
                />
                <ReferenceDot
                  x={m.apogee_time_s}
                  y={m.apogee_altitude_m}
                  r={6}
                  fill="#10b981"
                  stroke="#ffffff"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Grafik 2: Hiz ve Ivme */}
        <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="text-base font-semibold text-white print-text-dark mb-4">
            Dikey Hız (m/s) ve İvme (G-Kuvveti) - Zaman Grafiği
          </h2>
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={series} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="t" stroke="#94a3b8" tick={{ fontSize: 11 }} unit=" s" />
                <YAxis yAxisId="left" stroke="#38bdf8" tick={{ fontSize: 11 }} unit=" m/s" />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  stroke="#f59e0b"
                  tick={{ fontSize: 11 }}
                  unit=" G"
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#334155',
                    fontSize: '12px',
                  }}
                />
                <Legend />
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey="vz"
                  name="Dikey Hız (m/s)"
                  stroke="#38bdf8"
                  strokeWidth={2}
                  dot={false}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="accel_g"
                  name="İvme (G)"
                  stroke="#f59e0b"
                  strokeWidth={1.8}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Grafik 3 & 4: Atmosfer ve GPS */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {hasAtmosphere && (
            <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <h2 className="text-base font-semibold text-white print-text-dark mb-4">
                Atmosferik Sensörler (Basınç ve Sıcaklık)
              </h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={series}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="t" stroke="#94a3b8" tick={{ fontSize: 11 }} unit=" s" />
                    <YAxis yAxisId="p" stroke="#818cf8" tick={{ fontSize: 11 }} />
                    <YAxis
                      yAxisId="temp"
                      orientation="right"
                      stroke="#fb7185"
                      tick={{ fontSize: 11 }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#0f172a',
                        borderColor: '#334155',
                        fontSize: '12px',
                      }}
                    />
                    <Legend />
                    <Line
                      yAxisId="p"
                      type="monotone"
                      dataKey="pressure"
                      name="Basınç (hPa)"
                      stroke="#818cf8"
                      strokeWidth={2}
                      dot={false}
                    />
                    <Line
                      yAxisId="temp"
                      type="monotone"
                      dataKey="temp"
                      name="Sıcaklık (°C)"
                      stroke="#fb7185"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}

          {gpsPoints.length > 0 && (
            <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <div className="flex items-center gap-2 mb-4">
                <MapPin className="w-4 h-4 text-emerald-400" />
                <h2 className="text-base font-semibold text-white print-text-dark">
                  2D GPS Uçuş İzi (Enlem / Boylam)
                </h2>
              </div>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ScatterChart margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis
                      type="number"
                      dataKey="lon"
                      name="Boylam"
                      domain={['auto', 'auto']}
                      stroke="#94a3b8"
                      tick={{ fontSize: 10 }}
                    />
                    <YAxis
                      type="number"
                      dataKey="lat"
                      name="Enlem"
                      domain={['auto', 'auto']}
                      stroke="#94a3b8"
                      tick={{ fontSize: 10 }}
                    />
                    <ZAxis type="number" dataKey="alt" range={[20, 90]} name="İrtifa (m)" />
                    <Tooltip
                      cursor={{ strokeDasharray: '3 3' }}
                      contentStyle={{
                        backgroundColor: '#0f172a',
                        borderColor: '#334155',
                        fontSize: '12px',
                      }}
                    />
                    <Scatter name="GPS Konumu" data={gpsPoints} fill="#10b981" />
                  </ScatterChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}
        </div>

        {/* Veri Kalitesi ve Anomali Tablosu */}
        <section className="print-card bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="text-base font-semibold text-white print-text-dark mb-4">
            Veri Kalitesi ve Sensör Anomali Denetimi
          </h2>
          {flight.anomalies.length === 0 ? (
            <div className="flex items-center gap-2 text-sm text-emerald-400">
              <CheckCircle2 className="w-5 h-5" />
              <span>
                Uçuş telemetrisinde paket kopması, aşırı sensör sıçraması veya sert iniş anomalisi tespit edilmedi.
              </span>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase">
                  <tr>
                    <th className="px-4 py-2.5">Zaman (sn)</th>
                    <th className="px-4 py-2.5">Önem</th>
                    <th className="px-4 py-2.5">Anomali Türü</th>
                    <th className="px-4 py-2.5">Açıklama</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {flight.anomalies.map((an) => (
                    <tr key={an.id}>
                      <td className="px-4 py-2.5 font-mono text-slate-200 print-text-dark">
                        {an.timestamp_s.toFixed(2)} s
                      </td>
                      <td className="px-4 py-2.5">
                        <span
                          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-semibold ${
                            an.severity === 'CRITICAL'
                              ? 'bg-rose-500/20 text-rose-300'
                              : 'bg-amber-500/20 text-amber-300'
                          }`}
                        >
                          <AlertTriangle className="w-3 h-3" />
                          {an.severity}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-slate-300 print-text-dark">
                        {an.anomaly_type}
                      </td>
                      <td className="px-4 py-2.5 text-slate-300 print-text-dark">
                        {an.description}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
