function ScoreDial({ score, size = "md" }) {
  const dimension = size === "lg" ? 88 : 56
  const strokeWidth = size === "lg" ? 6 : 4
  const radius = (dimension - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const pct = Math.min(Math.max((score || 0) / 10, 0), 1)
  const offset = circumference * (1 - pct)

  const color = score >= 7 ? '#4ADE80' : score >= 4 ? '#E8A33D' : '#F87171'

  return (
    <div className="relative" style={{ width: dimension, height: dimension }}>
      <svg width={dimension} height={dimension} className="-rotate-90">
        <circle
          cx={dimension / 2} cy={dimension / 2} r={radius}
          fill="none" stroke="#1E293B" strokeWidth={strokeWidth}
        />
        <circle
          cx={dimension / 2} cy={dimension / 2} r={radius}
          fill="none" stroke={color} strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className={`font-mono font-semibold ${size === 'lg' ? 'text-xl' : 'text-sm'}`} style={{ color }}>
          {score?.toFixed(1) ?? '—'}
        </span>
      </div>
    </div>
  )
}

export default ScoreDial