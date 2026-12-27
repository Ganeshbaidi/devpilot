type Props = {
  path: string
  diff: string
}

function lineClass(line: string) {
  if (line.startsWith('+')) return 'diff-added'
  if (line.startsWith('-')) return 'diff-removed'
  if (line.startsWith('@@')) return 'diff-place'
  return undefined
}

export default function DiffView({ path, diff }: Props) {
  // The lines before the first @@ are only for Git, so we don't show them.
  const lines = diff.slice(diff.indexOf('@@')).trimEnd().split('\n')

  return (
    <div className="diff">
      <code className="diff-path">{path}</code>
      <pre>
        {lines.map((line, index) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: lines can repeat and never move
          <span key={index} className={lineClass(line)}>
            {line}
          </span>
        ))}
      </pre>
    </div>
  )
}
