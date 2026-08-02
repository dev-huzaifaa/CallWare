import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../supabaseClient'
import { Link } from 'react-router-dom'
import Layout from '../components/Layout'
import PillWaveform from '../components/PillWaveform'
import UploadModal from '../components/UploadModal'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

function ScoreBadge({ score }) {
  const color = score >= 7 ? 'text-positive border-positive/30 bg-positive/10'
    : score >= 4 ? 'text-amber border-amber/30 bg-amber/10'
    : 'text-negative border-negative/30 bg-negative/10'
  return (
    <span className={`font-mono text-sm px-3 py-1 rounded-full border ${color}`}>
      {score?.toFixed(1) ?? '—'}
    </span>
  )
}

function avatarColor(score) {
  if (score >= 7) return 'bg-positive/20 text-positive'
  if (score >= 4) return 'bg-amber/20 text-amber'
  return 'bg-negative/20 text-negative'
}

function StatCard({ label, value, sub, barPct, barColor }) {
  return (
    <div className="bg-panel border border-hairline rounded-xl p-5">
      <p className="text-xs text-text-muted mb-2">{label}</p>
      <div className="flex items-baseline gap-2 mb-3">
        <span className="font-display font-bold text-3xl">{value}</span>
        {sub && <span className="text-xs text-positive">{sub}</span>}
      </div>
      {barPct !== undefined && (
        <div className="h-1.5 bg-hairline rounded-full overflow-hidden">
          <div className={`h-full ${barColor} rounded-full`} style={{ width: `${barPct}%` }} />
        </div>
      )}
    </div>
  )
}

function LivePulse() {
  const [insights, setInsights] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchInsights() {
      try {
        const res = await fetch(`${API_BASE}/insights`)
        const data = await res.json()
        setInsights(data)
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchInsights()
  }, [])

  if (loading) {
    return (
      <div className="bg-panel border border-hairline rounded-xl p-5 h-full min-h-0 flex flex-col">
        <p className="font-display font-medium mb-2">Live Pulse</p>
        <p className="text-xs text-text-muted">Analyzing topics…</p>
      </div>
    )
  }

  if (!insights || insights.topics.length === 0) {
    return (
      <div className="bg-panel border border-hairline rounded-xl p-5 h-full min-h-0 flex flex-col">
        <p className="font-display font-medium mb-2">Live Pulse</p>
        <p className="text-xs text-text-muted">{insights?.recommendation || 'Upload more calls to see insights.'}</p>
      </div>
    )
  }

  return (
    <div className="bg-panel border border-hairline rounded-xl p-5 h-full min-h-0 flex flex-col">
      <p className="font-display font-medium mb-4 shrink-0">Live Pulse</p>
      <p className="text-xs text-text-muted mb-3 shrink-0">Top concerns ({insights.total_calls} calls analyzed)</p>
      <div className="space-y-3 mb-4 flex-1 overflow-y-auto pr-1">
        {insights.topics.map((t, i) => (
          <div key={i}>
            <div className="flex justify-between text-xs mb-1">
              <span className="font-medium">{t.label}</span>
              <span className="text-text-muted">{t.pct}%</span>
            </div>
            <div className="h-1.5 bg-hairline rounded-full overflow-hidden">
              <div className="h-full bg-amber rounded-full" style={{ width: `${t.pct}%` }} />
            </div>
          </div>
        ))}
      </div>
      <div className="flex items-start gap-2 text-xs text-amber bg-amber/10 border border-amber/20 rounded-lg p-3 shrink-0">
         {insights.recommendation}
      </div>
    </div>
  )
}

function Dashboard() {
  const [calls, setCalls] = useState([])
  const [showUpload, setShowUpload] = useState(false)
  const navigate = useNavigate()

  async function fetchCalls() {
    const { data, error } = await supabase.from('calls').select('*').order('created_at', { ascending: false })
    if (!error) setCalls(data)
  }

  useEffect(() => {
    fetchCalls()
  }, [])

  const avgScore = calls.length ? (calls.reduce((s, c) => s + (c.overall_score || 0), 0) / calls.length).toFixed(1) : '0.0'
  const resolvedCount = calls.filter(c => c.scores?.issue_resolved).length
  const resolutionRate = calls.length ? ((resolvedCount / calls.length) * 100).toFixed(0) : 0

  return (
    <Layout>
      <div className="h-full flex flex-col">
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3 md:gap-4 mb-4">
          <StatCard label="Average Score" value={avgScore} sub="+0.4%" barPct={avgScore * 10} barColor="bg-amber" />
          <StatCard label="Calls Analyzed" value={calls.length} sub="This Month" />
          <StatCard label="Resolution Rate" value={`${resolutionRate}%`} sub="Exceeding benchmark" barColor="bg-positive" />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 md:gap-6 flex-1 min-h-0">
          <div className="col-span-1 lg:col-span-2 bg-panel border border-hairline rounded-xl overflow-hidden h-[360px] flex flex-col min-h-0">
          <div className="flex items-center justify-between px-5 py-4 border-b border-hairline shrink-0">
            <span className="font-display font-medium">Recent Call Log</span>
            <div className="flex items-center gap-3">
              <span className="text-xs text-text-muted">Total: {calls.length}</span>
              <button
                onClick={() => setShowUpload(true)}
                className="bg-amber text-console text-xs font-medium px-3 py-1.5 rounded-lg hover:bg-amber/90 transition-colors"
              >
                Upload call
              </button>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto min-h-0">
            {calls.slice(0, 20).map(call => (
              <Link
                to={`/call/${call.id}`}
                key={call.id}
                className="flex flex-col sm:flex-row sm:items-center gap-3 sm:gap-4 px-4 sm:px-5 py-4 hover:bg-console/40 transition-colors border-b border-hairline last:border-0"
              >
                <div className={`w-9 h-9 rounded-full flex items-center justify-center text-xs font-medium shrink-0 ${avatarColor(call.overall_score)}`}>
                  {(call.agent_name || '?').slice(0, 2).toUpperCase()}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{call.agent_name || 'Unknown'}</p>
                  <p className="text-xs text-text-muted">{call.duration_seconds}s · {new Date(call.created_at).toLocaleDateString()}</p>
                </div>
                <div className="hidden sm:block">
                  <PillWaveform utterances={call.transcript?.utterances} />
                </div>
                <ScoreBadge score={call.overall_score} />
              </Link>
            ))}
          </div>
        </div>

          <div className="h-[360px] min-h-0">
            <LivePulse />
          </div>
        </div>
      </div>

      {showUpload && (
        <UploadModal
          onClose={() => setShowUpload(false)}
          onUploaded={(callId) => {
            setShowUpload(false)
            navigate(`/call/${callId}`)
          }}
        />
      )}
    </Layout>
  )
}
export default Dashboard