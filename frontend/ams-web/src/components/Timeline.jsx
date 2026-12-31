import { describeEvent, eventText } from '../utils/describeEvent.js'
import { formatDate } from '../utils/format.js'

export default function Timeline({ entries }) {
  return (
    <ol className="timeline">
      {entries.map((entry) => (
        <li key={entry.id}>
          <div><strong>{entry.actor}</strong> {describeEvent(entry)}</div>
          {eventText(entry) && <blockquote>{eventText(entry)}</blockquote>}
          <div className="muted">{formatDate(entry.created_at)}</div>
        </li>
      ))}
    </ol>
  )
}
