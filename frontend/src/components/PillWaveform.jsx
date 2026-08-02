function PillWaveform({ utterances }) {
  if (!utterances || utterances.length === 0) return <div className="text-text-muted text-xs">—</div>

  const heightFor = (i) => {
    const wave = (Math.sin(i * 1.9) + 1) / 2
    return 12 + wave * 12
  }

  const colorFor = (s) => {
    if (s === 'POSITIVE') return 'bg-positive'
    if (s === 'NEGATIVE') return 'bg-negative'
    return 'bg-text-muted/50'
  }

  return (
    <div className="flex items-center gap-[3px] h-6">
      {utterances.slice(0, 10).map((u, i) => (
        <div
          key={i}
          className={`w-2 rounded-full ${colorFor(u.sentiment)}`}
          style={{ height: heightFor(i) }}
        />
      ))}
    </div>
  )
}
export default PillWaveform