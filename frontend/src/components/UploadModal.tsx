import { useState, type ChangeEvent } from 'react'
import {
  X,
  UploadCloud,
  FileSpreadsheet,
  SlidersHorizontal,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react'
import { api } from '../api/client'
import type { ColumnPreviewResponse, FlightDetail, Vehicle } from '../types'

interface UploadModalProps {
  vehicles: Vehicle[]
  onClose: () => void
  onUploaded: (flight: FlightDetail) => void
}

const FIELD_META: {
  key: string
  label: string
  required?: boolean
  hint: string
}[] = [
  { key: 'time', label: 'Zaman (time)', required: true, hint: 'Saniye, ms veya ISO tarih' },
  { key: 'altitude', label: 'İrtifa (altitude)', hint: 'Metre (yoksa basınçtan hesaplanır)' },
  { key: 'pressure', label: 'Basınç (pressure)', hint: 'hPa veya Pa (ISA barometrik irtifa)' },
  { key: 'velocity_z', label: 'Dikey Hız (velocity_z)', hint: 'm/s (yoksa türevlenir)' },
  { key: 'accel_z', label: 'Dikey İvme / G (accel_z)', hint: 'G veya m/s²' },
  { key: 'temperature', label: 'Sıcaklık (temperature)', hint: '°C' },
  { key: 'latitude', label: 'GPS Enlem (latitude)', hint: 'Ondalık derece' },
  { key: 'longitude', label: 'GPS Boylam (longitude)', hint: 'Ondalık derece' },
]

export function UploadModal({ vehicles, onClose, onUploaded }: UploadModalProps) {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<ColumnPreviewResponse | null>(null)
  const [mapping, setMapping] = useState<Record<string, string | null>>({})
  const [title, setTitle] = useState('')
  const [vehicleId, setVehicleId] = useState<string>(
    vehicles.length > 0 ? String(vehicles[0].id) : ''
  )
  const [smoothingWindow, setSmoothingWindow] = useState(11)
  const [loadingPreview, setLoadingPreview] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0]
    if (!selected) return
    setFile(selected)
    setError(null)
    setLoadingPreview(true)
    if (!title) {
      setTitle(selected.name.replace(/\.csv$/i, ''))
    }
    try {
      const prev = await api.previewColumns(selected)
      setPreview(prev)
      setMapping(prev.suggested_mapping)
    } catch (err) {
      setPreview(null)
      setError(err instanceof Error ? err.message : 'CSV önizlemesi alınamadı.')
    } finally {
      setLoadingPreview(false)
    }
  }

  const handleAnalyze = async () => {
    if (!file) return
    if (!mapping.time) {
      setError('Lütfen "Zaman (time)" sütununu eşleştirin.')
      return
    }
    if (!mapping.altitude && !mapping.pressure) {
      setError('Lütfen "İrtifa" veya "Basınç" sütunlarından en az birini eşleştirin.')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      const detail = await api.uploadFlight({
        file,
        title: title || file.name,
        vehicleId: vehicleId ? Number(vehicleId) : null,
        columnMapping: mapping,
        smoothingWindow,
      })
      onUploaded(detail)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analiz sırasında hata oluştu.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-3xl shadow-2xl overflow-hidden my-8">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <UploadCloud className="w-5 h-5 text-sky-400" />
            <h2 className="text-lg font-semibold text-white">
              Yeni Telemetri CSV Yükle ve Analiz Et
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-6 max-h-[80vh] overflow-y-auto">
          {/* 1. Dosya Secimi */}
          <div>
            <label className="block border-2 border-dashed border-slate-700 hover:border-sky-500/70 rounded-xl p-6 text-center cursor-pointer transition bg-slate-950/50">
              <input
                type="file"
                accept=".csv,.txt"
                onChange={handleFileChange}
                className="hidden"
              />
              <FileSpreadsheet className="w-9 h-9 text-sky-400 mx-auto mb-2" />
              {file ? (
                <div>
                  <p className="text-sm font-medium text-white">{file.name}</p>
                  <p className="text-xs text-slate-400 mt-1">
                    {(file.size / 1024).toFixed(1)} KB
                    {preview ? ` • ~${preview.estimated_rows} satır • Ayırıcı: "${preview.delimiter === '\t' ? 'TAB' : preview.delimiter}"` : ''}
                  </p>
                </div>
              ) : (
                <div>
                  <p className="text-sm font-medium text-slate-200">
                    Aviyonik telemetri CSV dosyasını seçmek için tıklayın
                  </p>
                  <p className="text-xs text-slate-400 mt-1">
                    Virgül (,), noktalı virgül (;) veya sekme ayırıcılı CSV dosyaları otomatik tanınır
                  </p>
                </div>
              )}
            </label>
          </div>

          {loadingPreview && (
            <div className="text-sm text-sky-300 text-center py-2">
              CSV sütunları okunuyor ve otomatik eşleştirme hazırlanıyor...
            </div>
          )}

          {preview && (
            <>
              {/* 2. Ucus Bilgileri */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Uçuş / Test Başlığı
                  </label>
                  <input
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-sky-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Hava Aracı Profili
                  </label>
                  <select
                    value={vehicleId}
                    onChange={(e) => setVehicleId(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-sky-500"
                  >
                    <option value="">Seçilmedi</option>
                    {vehicles.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* 3. Esnek Sutun Eslestirme */}
              <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <SlidersHorizontal className="w-4 h-4 text-sky-400" />
                    <h3 className="text-sm font-semibold text-white">
                      Esnek Sütun Eşleştirme (Column Mapping)
                    </h3>
                  </div>
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <span>Filtre Penceresi:</span>
                    <select
                      value={smoothingWindow}
                      onChange={(e) => setSmoothingWindow(Number(e.target.value))}
                      className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-slate-200"
                    >
                      <option value={5}>5 (Hafif)</option>
                      <option value={11}>11 (Önerilen)</option>
                      <option value={21}>21 (Güçlü)</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {FIELD_META.map((f) => (
                    <div key={f.key} className="flex flex-col gap-1">
                      <label className="text-xs text-slate-300 flex items-center justify-between">
                        <span>
                          {f.label}
                          {f.required && <span className="text-rose-400 ml-1">*</span>}
                        </span>
                        <span className="text-[11px] text-slate-500">{f.hint}</span>
                      </label>
                      <select
                        value={mapping[f.key] ?? ''}
                        onChange={(e) =>
                          setMapping((prev) => ({
                            ...prev,
                            [f.key]: e.target.value || null,
                          }))
                        }
                        className="px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white focus:outline-none focus:border-sky-500"
                      >
                        <option value="">— Kullanma —</option>
                        {preview.columns.map((col) => (
                          <option key={col} value={col}>
                            {col}
                          </option>
                        ))}
                      </select>
                    </div>
                  ))}
                </div>
              </div>

              {/* 4. Ilk 3 Satir Onizleme */}
              {preview.sample_rows.length > 0 && (
                <div>
                  <p className="text-xs font-medium text-slate-400 mb-2 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                    CSV İlk Satır Önizlemesi
                  </p>
                  <div className="overflow-x-auto border border-slate-800 rounded-lg">
                    <table className="w-full text-left text-xs text-slate-300">
                      <thead className="bg-slate-950 text-slate-400">
                        <tr>
                          {preview.columns.map((col) => (
                            <th key={col} className="px-3 py-2 font-medium whitespace-nowrap">
                              {col}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {preview.sample_rows.slice(0, 3).map((row, idx) => (
                          <tr key={idx}>
                            {preview.columns.map((col) => (
                              <td key={col} className="px-3 py-1.5 whitespace-nowrap">
                                {row[col]}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          )}

          {error && (
            <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-slate-800 flex items-center justify-end gap-3 bg-slate-950/60">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg text-sm text-slate-300 hover:bg-slate-800"
          >
            İptal
          </button>
          <button
            type="button"
            disabled={!file || !preview || submitting}
            onClick={handleAnalyze}
            className="px-5 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-sm font-semibold text-white transition"
          >
            {submitting ? 'Analiz Ediliyor...' : 'Bulutta Analiz Et ve Raporla'}
          </button>
        </div>
      </div>
    </div>
  )
}
