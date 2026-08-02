import { useEffect, useState } from 'react'
import { supabase } from '../supabaseClient'
import Layout from '../components/Layout'

function avatarColor(score) {
  if (score >= 7) return 'bg-positive/20 text-positive'
  if (score >= 4) return 'bg-amber/20 text-amber'
  return 'bg-negative/20 text-negative'
}

function Agents() {
  const [agents, setAgents] = useState([])

  useEffect(() => {
    async function fetchAgents() {
      const { data, error } = await supabase.from('calls').select('*')
      if (error || !data) return

      const grouped = {}
      data.forEach(call => {
        const name = call.agent_name || 'Unknown'
        if (!grouped[name]) grouped[name] = { name, calls: [], totalScore: 0, resolved: 0 }
        grouped[name].calls.push(call)
        grouped[name].totalScore += call.overall_score || 0
        if (call.scores?.issue_resolved) grouped[name].resolved += 1
      })

      const list = Object.values(grouped).map(a => ({
        name: a.name,
        callCount: a.calls.length,
        avgScore: a.calls.length ? a.totalScore / a.calls.length : 0,
        resolutionRate: a.calls.length ? Math.round((a.resolved / a.calls.length) * 100) : 0,
      })).sort((a, b) => b.avgScore - a.avgScore)

      setAgents(list)
    }
    fetchAgents()
  }, [])

  return (
    <Layout>
      <div className="h-full flex flex-col min-h-0">
        <h1 className="font-display font-bold text-2xl sm:text-3xl mb-4 sm:mb-6 shrink-0">Agents</h1>

        <div className="flex-1 overflow-y-auto min-h-0 pr-1 scrollbar-hide">
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 md:gap-6 pb-2">
            {agents.map(agent => (
              <div key={agent.name} className="bg-panel border border-hairline rounded-xl p-4 sm:p-5">
                <div className="flex items-center gap-3 mb-4">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center text-sm font-medium shrink-0 ${avatarColor(agent.avgScore)}`}>
                    {agent.name.slice(0, 2).toUpperCase()}
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium truncate">{agent.name}</p>
                    <p className="text-xs text-text-muted">{agent.callCount} calls</p>
                  </div>
                </div>
                <div className="flex items-center justify-between text-sm border-t border-hairline pt-3">
                  <span className="text-text-muted">Avg Score</span>
                  <span className="font-mono">{agent.avgScore.toFixed(1)}</span>
                </div>
                <div className="flex items-center justify-between text-sm mt-2">
                  <span className="text-text-muted">Resolution Rate</span>
                  <span className="font-mono">{agent.resolutionRate}%</span>
                </div>
              </div>
            ))}
            {agents.length === 0 && (
              <p className="text-text-muted text-sm col-span-1 sm:col-span-2 xl:col-span-3">
                No agent data yet — upload some calls first.
              </p>
            )}
          </div>
        </div>
      </div>
    </Layout>
  )
}
export default Agents