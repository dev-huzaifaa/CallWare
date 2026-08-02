function SentimentMeter({ utterances, size = "row" }) {
  if (!utterances || utterances.length === 0) {
    return <div className="text-text-muted text-xs font-mono">—</div>
  }

  const barHeight = size === "row" ? 18 : 40
  const barWidth = size === "row" ? 3 : 6
  const gap = size === "row" ? 2 : 3

  const colorFor = (sentiment) => {
    if (sentiment === "POSITIVE") return "bg-positive"
    if (sentiment === "NEGATIVE") return "bg-negative"
    return "bg-text-muted"
  }

  // Vary height slightly per bar so it reads like a real audio level meter, not a flat row
  const heightFor = (sentiment, i) => {
    const base = sentiment === "NEUTRAL" ? 0.45 : 0.7
    const variation = (Math.sin(i * 1.7) + 1) / 2 * 0.3
    return Math.round((base + variation) * barHeight)
  }

  return (
    <div className="flex items-end" style={{ height: barHeight, gap }}>
      {utterances.map((u, i) => (
        <div
          key={i}
          className={`${colorFor(u.sentiment)} rounded-sm transition-all`}
          style={{ width: barWidth, height: heightFor(u.sentiment, i) }}
        />
      ))}
    </div>
  )
}

export default SentimentMeter