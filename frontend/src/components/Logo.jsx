function Logo({ size = 22 }) {
  const heights = [0.4, 0.65, 1, 0.65, 0.4]
  return (
    <div className="flex items-end gap-[3px]" style={{ height: size }}>
      {heights.map((h, i) => (
        <div key={i} className="w-[3px] rounded-full bg-amber" style={{ height: `${h * 100}%` }} />
      ))}
    </div>
  )
}
export default Logo