import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Rocket,
  Plus,
  Trash2,
  FileBarChart2,
  LogOut,
  UploadCloud,
  Server,
  Gauge,
  Activity,
  AlertTriangle,
} from 'lucide-react'
import { api, clearAuth } from '../api/client'
import { UploadModal } from '../components/UploadModal'
import type { FlightSummary, User, Vehicle, VehicleType } from '../types'

interface DashboardPageProps {
  user: User
  onLogout: () => void
}

const VEHICLE_LABELS: Record<VehicleType, string> = {
  ROCKET: 'Model / Yüksek İrtifa Roketi',
  UAV_FIXED: 'Sabit Kanat İHA',
  UAV_ROTARY: 'Döner Kanat İHA',
}

export function DashboardPage({ user, onLogout }: DashboardPageProps) {
  const navigate = useNavigate()
  const [flights, setFlights] = useState<FlightSummary[]>([])
  const [vehicles, setVehicles] = useState<Vehicle[]>([])
  const [loading, setLoading] = useState(true)
  const [showUpload, setShowUpload] = useState(false)
  const [showVehicleForm, setShowVehicleForm] = useState(false)
  const [vName, setVName] = useState('')
  const [vType, setVType] = useState<VehicleType>('ROCKET')
  const [vMass, setVMass] = useState('')
  const [error, setError] = useState<string | null>(null)

  const loadAll = async () => {
    setLoading(true)
    try {
      const [fl, vh] = await Promise.all([api.listFlights(), api.listVehicles()])
      setFlights(fl)
      setVehicles(vh)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Veriler yuklenemedi.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadAll()
  }, [])

  const handleAddVehicle = async (e: FormEvent) => {
    e.preventDefault()
    if (!vName.trim()) return
    try {
      const created = await api.createVehicle({
        name: vName,
        vehicle_type: vType,
        dry_mass_kg: vMass ? Number(vMass) : null,
        description: null,
      })
      setVehicles((prev) => [created, ...prev])
      setVName('')
      setVMass('')
      setShowVehicleForm(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Hava araci eklenemedi.')
    }
  }

  const handleDeleteVehicle = async (id: number) => {
    await api.deleteVehicle(id)
    setVehicles((prev) => prev.filter((v) => v.id !== id))
  }

  const handleDeleteFlight = async (id: number) => {
    await api.deleteFlight(id)
    setFlights((prev) => prev.filter((f) => f.id !== id))
  }

  const maxApogee = flights.reduce(
    (acc, f) => Math.max(acc, f.apogee_altitude_m ?? 0),
    0
  )
  const totalRows = flights.reduce((acc, f) => acc + f.row_count, 0)

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Ust Cubuk */}
      <header className="border-b border-slate-800 bg-slate-900/70 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-sky-500/15 border border-sky-500/30 text-sky-400">
              <Rocket className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white">
                Uçuş Sonrası Telemetri CSV Analiz Portalı
              </h1>
              <p className="text-xs text-slate-400">
                Hoş geldiniz, {user.full_name} ({user.email})
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setShowUpload(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-sm font-semibold text-white transition shadow"
            >
              <UploadCloud className="w-4 h-4" />
              Yeni CSV Yükle
            </button>
            <button
              type="button"
              onClick={() => {
                clearAuth()
                onLogout()
              }}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-700 hover:bg-slate-800 text-xs text-slate-300"
            >
              <LogOut className="w-4 h-4" />
              Çıkış
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm">
            {error}
          </div>
        )}

        {/* Ozet Kartlar */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
              <span>Analiz Edilen Uçuş</span>
              <FileBarChart2 className="w-4 h-4 text-sky-400" />
            </div>
            <p className="text-2xl font-bold text-white">{flights.length}</p>
            <p className="text-xs text-slate-500 mt-1">
              Kayıtlı {vehicles.length} hava aracı profili
            </p>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
              <span>En Yüksek Tepe Noktası (Apogee)</span>
              <Gauge className="w-4 h-4 text-emerald-400" />
            </div>
            <p className="text-2xl font-bold text-white">
              {maxApogee.toLocaleString('tr-TR', { maximumFractionDigits: 1 })} m
            </p>
            <p className="text-xs text-slate-500 mt-1">AGL (Kalkış noktasına göre)</p>
          </div>

          <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
            <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
              <span>Toplam İşlenen Telemetri Satırı</span>
              <Activity className="w-4 h-4 text-indigo-400" />
            </div>
            <p className="text-2xl font-bold text-white">
              {totalRows.toLocaleString('tr-TR')}
            </p>
            <p className="text-xs text-slate-500 mt-1">Savitzky-Golay süzgeci ile</p>
          </div>
        </div>

        {/* Hava Araclari Yonetimi */}
        <section className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-white">
              Hava Aracı Profilleri
            </h2>
            <button
              type="button"
              onClick={() => setShowVehicleForm((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-sky-300"
            >
              <Plus className="w-3.5 h-3.5" />
              Araç Ekle
            </button>
          </div>

          {showVehicleForm && (
            <form
              onSubmit={handleAddVehicle}
              className="mb-4 p-4 rounded-xl bg-slate-950 border border-slate-800 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end"
            >
              <div>
                <label className="block text-xs text-slate-400 mb-1">Araç Adı</label>
                <input
                  type="text"
                  required
                  value={vName}
                  onChange={(e) => setVName(e.target.value)}
                  placeholder="Örn: KOU-ROKET-02"
                  className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Tip</label>
                <select
                  value={vType}
                  onChange={(e) => setVType(e.target.value as VehicleType)}
                  className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
                >
                  <option value="ROCKET">Roket</option>
                  <option value="UAV_FIXED">Sabit Kanat İHA</option>
                  <option value="UAV_ROTARY">Döner Kanat İHA</option>
                </select>
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">
                  Kuru Kütle (kg)
                </label>
                <input
                  type="number"
                  step="0.1"
                  value={vMass}
                  onChange={(e) => setVMass(e.target.value)}
                  placeholder="12.5"
                  className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
                />
              </div>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-semibold text-white"
              >
                Kaydet
              </button>
            </form>
          )}

          {vehicles.length === 0 ? (
            <p className="text-xs text-slate-400">
              Henüz kayıtlı hava aracı yok. Yukarıdan yeni bir platform ekleyebilirsiniz.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {vehicles.map((v) => (
                <div
                  key={v.id}
                  className="p-3.5 rounded-xl bg-slate-950/70 border border-slate-800 flex items-center justify-between gap-3"
                >
                  <div>
                    <p className="text-sm font-medium text-white">{v.name}</p>
                    <p className="text-xs text-slate-400">
                      {VEHICLE_LABELS[v.vehicle_type] ?? v.vehicle_type}
                      {v.dry_mass_kg ? ` • ${v.dry_mass_kg} kg` : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteVehicle(v.id)}
                    title="Sil"
                    className="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-slate-800"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Ucus Raporlari Tablosu */}
        <section className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">
              Uçuş Telemetri Kayıtları ve Analizler
            </h2>
            <span className="text-xs text-slate-400">
              Toplam {flights.length} kayıt
            </span>
          </div>

          {loading ? (
            <div className="p-8 text-center text-sm text-slate-400">
              Uçuş kayıtları yükleniyor...
            </div>
          ) : flights.length === 0 ? (
            <div className="p-10 text-center">
              <p className="text-sm text-slate-300 mb-3">
                Henüz yüklenmiş bir telemetri CSV dosyası bulunmuyor.
              </p>
              <button
                type="button"
                onClick={() => setShowUpload(true)}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-semibold text-white"
              >
                <UploadCloud className="w-4 h-4" />
                İlk CSV Dosyanızı Yükleyin
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-950 text-xs uppercase text-slate-400">
                  <tr>
                    <th className="px-5 py-3">Uçuş Başlığı</th>
                    <th className="px-4 py-3">Apogee</th>
                    <th className="px-4 py-3">Maks. Hız</th>
                    <th className="px-4 py-3">Maks. G</th>
                    <th className="px-4 py-3">Satır / Süre</th>
                    <th className="px-4 py-3">İşleyen Node</th>
                    <th className="px-4 py-3">Anomali</th>
                    <th className="px-5 py-3 text-right">İşlemler</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {flights.map((f) => (
                    <tr
                      key={f.id}
                      className="hover:bg-slate-800/40 transition cursor-pointer"
                      onClick={() => navigate(`/flights/${f.id}`)}
                    >
                      <td className="px-5 py-3.5">
                        <p className="font-medium text-white">{f.title}</p>
                        <p className="text-xs text-slate-400">
                          {f.vehicle_name ?? 'Platform belirtilmedi'} • {f.original_filename}
                        </p>
                      </td>
                      <td className="px-4 py-3.5 font-semibold text-emerald-400">
                        {f.apogee_altitude_m !== null
                          ? `${f.apogee_altitude_m.toFixed(1)} m`
                          : '—'}
                      </td>
                      <td className="px-4 py-3.5 text-slate-200">
                        {f.max_velocity_ms !== null
                          ? `${f.max_velocity_ms.toFixed(1)} m/s`
                          : '—'}
                      </td>
                      <td className="px-4 py-3.5 text-slate-200">
                        {f.max_accel_g !== null ? `${f.max_accel_g.toFixed(2)} G` : '—'}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-slate-300">
                        {f.row_count.toLocaleString('tr-TR')} satır
                        <br />
                        <span className="text-slate-500">
                          {f.processing_time_ms.toFixed(1)} ms
                        </span>
                      </td>
                      <td className="px-4 py-3.5">
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 text-xs text-sky-300 font-mono">
                          <Server className="w-3 h-3" />
                          {f.processed_by_container.slice(0, 12)}
                        </span>
                      </td>
                      <td className="px-4 py-3.5">
                        {f.anomaly_count > 0 ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 text-xs">
                            <AlertTriangle className="w-3 h-3" />
                            {f.anomaly_count}
                          </span>
                        ) : (
                          <span className="text-xs text-emerald-400">Temiz</span>
                        )}
                      </td>
                      <td
                        className="px-5 py-3.5 text-right whitespace-nowrap"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <button
                          type="button"
                          onClick={() => navigate(`/flights/${f.id}`)}
                          className="px-3 py-1.5 rounded-lg bg-sky-600/20 hover:bg-sky-600/30 text-sky-300 text-xs font-medium mr-2"
                        >
                          Raporu Aç
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteFlight(f.id)}
                          className="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-slate-800 align-middle"
                          title="Kaydı Sil"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>

      {showUpload && (
        <UploadModal
          vehicles={vehicles}
          onClose={() => setShowUpload(false)}
          onUploaded={(detail) => {
            setShowUpload(false)
            navigate(`/flights/${detail.id}`)
          }}
        />
      )}
    </div>
  )
}
