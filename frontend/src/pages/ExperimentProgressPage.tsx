import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import apiClient from '../api/client'

interface EvalCount { completadas: number; total: number }
interface Progress {
  validation: {
    cristopher_revisados: number
    benjamin_revisados: number
    consensuados: number
    total: number
    dataset_frozen: boolean
    frozen_at: string | null
  }
  evaluaciones: {
    cristopher_manuales: EvalCount
    cristopher_asistidas: EvalCount
    benjamin_manuales: EvalCount
    benjamin_asistidas: EvalCount
    total_manuales: EvalCount
    total_asistidas: EvalCount
    total_mediciones: EvalCount
  }
  evaluation_complete: boolean
}

function Bar({ value, total, color = '#3b82f6' }: { value: number; total: number; color?: string }) {
  const pct = total > 0 ? Math.min((value / total) * 100, 100) : 0
  return (
    <div style={{ background: '#e5e7eb', borderRadius: 4, height: 12, overflow: 'hidden', flex: 1 }}>
      <div style={{ width: `${pct}%`, background: color, height: '100%', transition: 'width 0.3s' }} />
    </div>
  )
}

function CountRow({ label, done, total, color }: { label: string; done: number; total: number; color?: string }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, margin: '6px 0' }}>
      <span style={{ width: 240, fontSize: 14 }}>{label}</span>
      <Bar value={done} total={total} color={color} />
      <span style={{ width: 60, textAlign: 'right', fontSize: 14, fontWeight: 600 }}>{done}/{total}</span>
    </div>
  )
}

function phase(p: Progress): string {
  if (p.evaluation_complete) return '✅ Fase 3 — Evaluación completa'
  if (p.evaluaciones.total_mediciones.completadas > 0) return '🔄 Fase 2 — Evaluación en curso'
  if (p.validation.dataset_frozen) return '🔄 Fase 2 — Dataset congelado, listo para evaluar'
  return '⏳ Fase 1 — Validación de etiquetas pendiente'
}

export default function ExperimentProgressPage() {
  const [progress, setProgress] = useState<Progress | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [exporting, setExporting] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    apiClient.get('/api/experiment/progress')
      .then((r: { data: Progress }) => setProgress(r.data))
      .catch((e: { response?: { data?: { detail?: string } } }) => setError(e.response?.data?.detail || 'Error al cargar progreso'))
  }, [])

  const handleExport = async () => {
    setExporting(true)
    try {
      const r = await apiClient.get('/api/results/export?format=json', { responseType: 'blob' })
      const url = URL.createObjectURL(r.data)
      const a = document.createElement('a')
      a.href = url
      a.download = `eva3_resultados_${new Date().toISOString().slice(0, 10)}.json`
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      alert('Error al exportar resultados')
    } finally {
      setExporting(false)
    }
  }

  if (error) return <div style={{ padding: 32, color: 'red' }}>{error}</div>
  if (!progress) return <div style={{ padding: 32 }}>Cargando progreso experimental…</div>

  const { validation: v, evaluaciones: e } = progress
  const totalMediciones = e.total_mediciones.completadas

  return (
    <div style={{ maxWidth: 800, margin: '0 auto', padding: 32 }}>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 4 }}>Progreso Experimental</h1>
      <p style={{ color: '#6b7280', marginBottom: 24 }}>
        Seguimiento en tiempo real desde la base de datos. Versión 1.4.0.
      </p>

      {/* Phase indicator */}
      <div style={{ background: '#f0f9ff', border: '1px solid #bae6fd', borderRadius: 8, padding: '12px 20px', marginBottom: 24, fontSize: 15, fontWeight: 600 }}>
        {phase(progress)}
      </div>

      {/* Validation section */}
      <section style={{ marginBottom: 32 }}>
        <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12 }}>
          Fase 1 — Validación de Etiquetas
          {v.dataset_frozen && <span style={{ marginLeft: 8, fontSize: 13, color: '#059669', fontWeight: 400 }}>🔒 Dataset congelado</span>}
        </h2>
        <CountRow label="Cristopher — revisados" done={v.cristopher_revisados} total={v.total} color="#6366f1" />
        <CountRow label="Benjamin — revisados" done={v.benjamin_revisados} total={v.total} color="#8b5cf6" />
        <CountRow label="Consensuados / aprobados" done={v.consensuados} total={v.total} color="#059669" />
        {v.dataset_frozen && v.frozen_at && (
          <p style={{ fontSize: 13, color: '#6b7280', marginTop: 8 }}>
            Congelado: {new Date(v.frozen_at).toLocaleString('es-CL')}
          </p>
        )}
        {!v.dataset_frozen && (
          <button
            onClick={() => navigate('/validation')}
            style={{ marginTop: 12, padding: '8px 16px', background: '#6366f1', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontSize: 14 }}
          >
            Ir a Validación →
          </button>
        )}
      </section>

      {/* Evaluation section */}
      <section style={{ marginBottom: 32 }}>
        <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12 }}>Fase 2 — Evaluaciones A/B</h2>

        <h3 style={{ fontSize: 15, color: '#374151', marginBottom: 8 }}>Cristopher Cortinez</h3>
        <CountRow label="Manuales (Escenario A)" done={e.cristopher_manuales.completadas} total={e.cristopher_manuales.total} color="#3b82f6" />
        <CountRow label="Asistidas (Escenario B)" done={e.cristopher_asistidas.completadas} total={e.cristopher_asistidas.total} color="#f59e0b" />

        <h3 style={{ fontSize: 15, color: '#374151', margin: '16px 0 8px' }}>Benjamin Muñoz</h3>
        <CountRow label="Manuales (Escenario A)" done={e.benjamin_manuales.completadas} total={e.benjamin_manuales.total} color="#3b82f6" />
        <CountRow label="Asistidas (Escenario B)" done={e.benjamin_asistidas.completadas} total={e.benjamin_asistidas.total} color="#f59e0b" />

        <h3 style={{ fontSize: 15, color: '#374151', margin: '16px 0 8px' }}>Totales</h3>
        <CountRow label="Total manuales" done={e.total_manuales.completadas} total={e.total_manuales.total} color="#3b82f6" />
        <CountRow label="Total asistidas" done={e.total_asistidas.completadas} total={e.total_asistidas.total} color="#f59e0b" />

        <div style={{ marginTop: 16, padding: '12px 20px', background: totalMediciones >= 100 ? '#d1fae5' : '#fef3c7', border: `1px solid ${totalMediciones >= 100 ? '#6ee7b7' : '#fcd34d'}`, borderRadius: 8 }}>
          <strong>Total mediciones: {totalMediciones} / 100</strong>
          {totalMediciones < 100 && (
            <span style={{ marginLeft: 8, fontSize: 13, color: '#92400e' }}>
              Faltan {100 - totalMediciones} mediciones
            </span>
          )}
        </div>

        <div style={{ display: 'flex', gap: 12, marginTop: 16 }}>
          <button
            onClick={() => navigate('/evaluation/manual')}
            style={{ padding: '8px 16px', background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontSize: 14 }}
          >
            🔵 Ir a Evaluación Manual →
          </button>
          <button
            onClick={() => navigate('/evaluation/assisted')}
            style={{ padding: '8px 16px', background: '#f59e0b', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer', fontSize: 14 }}
          >
            🤖 Ir a Evaluación Asistida →
          </button>
        </div>
      </section>

      {/* Export */}
      {progress.evaluation_complete && (
        <section>
          <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12 }}>Fase 3 — Resultados</h2>
          <button
            onClick={handleExport}
            disabled={exporting}
            style={{ padding: '10px 20px', background: '#059669', color: '#fff', border: 'none', borderRadius: 6, cursor: exporting ? 'not-allowed' : 'pointer', fontSize: 14 }}
          >
            {exporting ? 'Exportando…' : '⬇️ Exportar resultados (JSON)'}
          </button>
        </section>
      )}

      <p style={{ marginTop: 32, fontSize: 12, color: '#9ca3af' }}>
        Datos desde DB real · Sin mediciones inventadas · EVA3 INACAP 2026
      </p>
    </div>
  )
}
