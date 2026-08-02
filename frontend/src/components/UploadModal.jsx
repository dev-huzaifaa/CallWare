import { useState, useRef } from 'react'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const AGENTS = ["Sarah", "Mike", "Priya", "James", "Ahmed", "Lena"]

function UploadModal({ onClose, onUploaded }) {
  const [file, setFile] = useState(null)
  const [agentName, setAgentName] = useState('')
  const [status, setStatus] = useState('idle')
  const [errorMsg, setErrorMsg] = useState('')
  const fileInputRef = useRef(null)

  const handleFileSelect = (e) => {
    const selected = e.target.files[0]
    if (selected) setFile(selected)
  }

  const handleUpload = async () => {
    if (!file || status === 'uploading') return
    setStatus('uploading')
    setErrorMsg('')

    const formData = new FormData()
    formData.append('file', file)
    formData.append('agent_name', agentName)

    try {
      const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
      })
      if (!res.ok) throw new Error(`Upload failed: ${res.status}`)
      const data = await res.json()
      setStatus('done')
      if (onUploaded) onUploaded(data.call_id)
    } catch (err) {
      setStatus('error')
      setErrorMsg(err.message)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
  <div className="bg-panel border border-hairline rounded-xl p-5 sm:p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between mb-4">
          <span className="font-display font-medium text-lg">Upload call recording</span>
          <button onClick={onClose} className="text-text-muted hover:text-text-primary transition-colors">✕</button>
        </div>

        {status === 'idle' && (
          <>
            <label className="text-xs text-text-muted mb-1.5 block">Agent</label>
            <select
              value={agentName}
              onChange={(e) => setAgentName(e.target.value)}
              className="w-full mb-4 bg-console border border-hairline rounded-lg px-3 py-2 text-sm text-text-primary focus:outline-none focus:border-amber transition-colors"
            >
              <option value="">Select an agent</option>
              {AGENTS.map((name) => (
                <option key={name} value={name}>{name}</option>
              ))}
            </select>

            <div
              onClick={() => fileInputRef.current.click()}
              className="border border-dashed border-hairline rounded-xl p-8 text-center cursor-pointer hover:border-amber transition-colors"
            >
              <p className="text-sm text-text-muted">
                {file ? file.name : 'Click to select an audio file (.mp3, .wav, .m4a)'}
              </p>
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*"
              onChange={handleFileSelect}
              className="hidden"
            />
            <button
              onClick={handleUpload}
              disabled={!file || status === 'uploading'}
              className="w-full mt-4 bg-amber text-console font-medium text-sm py-2.5 rounded-lg disabled:opacity-40 disabled:cursor-not-allowed hover:bg-amber/90 transition-colors"
            >
              Upload and analyze
            </button>
          </>
        )}

        {status === 'uploading' && (
          <div className="text-center py-6">
            <p className="text-sm text-text-muted font-mono">Uploading…</p>
          </div>
        )}

        {status === 'done' && (
          <div className="text-center py-6">
            <p className="text-sm text-positive font-mono mb-1">Uploaded</p>
            <p className="text-xs text-text-muted">
              Processing in the background — this call will appear on your dashboard once transcription and scoring finish.
            </p>
            <button
              onClick={onClose}
              className="mt-4 text-xs font-mono border border-hairline rounded-lg px-3 py-2 hover:border-amber hover:text-amber transition-colors"
            >
              Close
            </button>
          </div>
        )}

        {status === 'error' && (
          <div className="text-center py-6">
            <p className="text-sm text-negative font-mono mb-1">Upload failed</p>
            <p className="text-xs text-text-muted">{errorMsg}</p>
            <button
              onClick={() => setStatus('idle')}
              className="mt-4 text-xs font-mono border border-hairline rounded-lg px-3 py-2 hover:border-amber hover:text-amber transition-colors"
            >
              Try again
            </button>
          </div>
        )}
      </div>
    </div>
  )
}

export default UploadModal