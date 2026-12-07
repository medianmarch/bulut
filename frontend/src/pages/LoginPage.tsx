import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Rocket, ShieldCheck, Sparkles, Cloud } from 'lucide-react'
import { api, saveAuth } from '../api/client'
import type { User } from '../types'

interface LoginPageProps {
  onAuthSuccess: (user: User) => void
}

export function LoginPage({ onAuthSuccess }: LoginPageProps) {
  const navigate = useNavigate()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const auth =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register(email, fullName, password)
      saveAuth(auth)
      onAuthSuccess(auth.user)
      navigate('/')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Islem sirasinda hata olustu.')
    } finally {
      setLoading(false)
    }
  }

  const handleDemo = async () => {
    setError(null)
    setLoading(true)
    try {
      const auth = await api.demoLogin()
      saveAuth(auth)
      onAuthSuccess(auth.user)
      navigate('/')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo girisi basarisiz.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center px-4 py-10 relative overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,_rgba(56,189,248,0.14),_transparent_45%),radial-gradient(circle_at_bottom_left,_rgba(99,102,241,0.14),_transparent_45%)] pointer-events-none" />

      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-2 gap-6 relative z-10">
        {/* Sol Tanitim Karti */}
        <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-8 flex flex-col justify-between backdrop-blur">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/10 border border-sky-500/30 text-sky-300 text-xs font-medium mb-6">
              <Cloud className="w-3.5 h-3.5" />
              Azure Bulut & Docker Sanallaştırma Mimarisi
            </div>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 rounded-xl bg-sky-500/15 border border-sky-500/30 text-sky-400">
                <Rocket className="w-7 h-7" />
              </div>
              <div>
                <h1 className="text-2xl font-bold tracking-tight text-white">
                  Aviyonik Telemetri Portalı
                </h1>
                <p className="text-xs text-slate-400">
                  Uçuş Sonrası CSV Analiz ve Raporlama Sistemi
                </p>
              </div>
            </div>
            <p className="text-sm text-slate-300 leading-relaxed mt-4">
              Roket ve İHA uçuşlarından elde edilen ham CSV telemetri kayıtlarını
              Savitzky-Golay sinyal filtrelemesi ile işleyin; tepe noktası
              (Apogee), uçuş fazları, dikey hız/G profili ve sensör anomalilerini
              saniyeler içinde raporlayın.
            </p>
          </div>

          <div className="mt-8 space-y-3 text-xs text-slate-400">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>Esnek Sütun Eşleştirme (Türkçe & İngilizce CSV desteği)</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>Otomatik Uçuş Fazı Durum Makinesi ve Anomali Denetimi</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
              <span>Tek Tıkla Yazdırılabilir PDF ve JSON Rapor Çıktısı</span>
            </div>
          </div>
        </div>

        {/* Sag Giris Formu */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl">
          <div className="flex rounded-lg bg-slate-950 p-1 mb-6 border border-slate-800">
            <button
              type="button"
              onClick={() => {
                setMode('login')
                setError(null)
              }}
              className={`flex-1 py-2 text-sm font-medium rounded-md transition ${
                mode === 'login'
                  ? 'bg-sky-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Giriş Yap
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register')
                setError(null)
              }}
              className={`flex-1 py-2 text-sm font-medium rounded-md transition ${
                mode === 'register'
                  ? 'bg-sky-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Kayıt Ol
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Ad Soyad
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Örn: Ahmet Yılmaz"
                  className="w-full px-3.5 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-sky-500"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                E-posta Adresi
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="muhendis@aviyonik.edu.tr"
                className="w-full px-3.5 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-sky-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Şifre
              </label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••"
                className="w-full px-3.5 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-sky-500"
              />
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-lg bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white font-semibold text-sm transition"
            >
              {loading
                ? 'İşleniyor...'
                : mode === 'login'
                ? 'Portala Giriş Yap'
                : 'Hesap Oluştur'}
            </button>
          </form>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px bg-slate-800 flex-1" />
            <span className="text-xs text-slate-500">veya</span>
            <div className="h-px bg-slate-800 flex-1" />
          </div>

          <button
            type="button"
            onClick={handleDemo}
            disabled={loading}
            className="w-full py-2.5 px-4 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 border border-emerald-500/40 text-emerald-300 font-medium text-sm flex items-center justify-center gap-2 transition"
          >
            <Sparkles className="w-4 h-4" />
            Demo Hesabı ile Hızlı Giriş (Hazır Örnek Uçuşlu)
          </button>
        </div>
      </div>
    </div>
  )
}
