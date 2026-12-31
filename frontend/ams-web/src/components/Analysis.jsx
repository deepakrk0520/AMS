import { formatDate } from '../utils/format.js'
import Alert from './Alert.jsx'

/** One analysis of the AI. Its text is shown as plain text, never as HTML. */
export default function Analysis({ analysis }) {
  const causes = analysis.possible_causes.toSorted((a, b) => b.confidence - a.confidence)

  return (
    <article className="panel">
      <h2>{analysis.summary}</h2>
      <p className="muted">Written by AI ({analysis.model}) · {formatDate(analysis.created_at)}</p>

      {analysis.warnings.length > 0 && (
        <Alert>
          <strong>Be careful with this analysis:</strong> {analysis.warnings.join(' ')}
        </Alert>
      )}

      <h3>Possible causes</h3>
      <ul className="rows">
        {causes.map(({ cause, confidence }) => (
          <li key={cause}>
            <span className="grow">{cause}</span>
            <meter value={confidence} aria-label={`Confidence for ${cause}`} />
            <span>{Math.round(confidence * 100)} %</span>
          </li>
        ))}
      </ul>

      {analysis.causal_chain.length > 0 && (
        <>
          <h3>From the cause to the symptom</h3>
          <ol>{analysis.causal_chain.map((step) => <li key={step}>{step}</li>)}</ol>
        </>
      )}

      <h3>Evidence</h3>
      <ul>{analysis.evidence.map((text) => <li key={text}>{text}</li>)}</ul>

      <h3>Recommended next steps</h3>
      <ol>{analysis.next_steps.map((text) => <li key={text}>{text}</li>)}</ol>

      {analysis.sources.length > 0 && (
        <>
          <h3>Knowledge used</h3>
          <ul>{analysis.sources.map((title) => <li key={title}>{title}</li>)}</ul>
        </>
      )}
    </article>
  )
}
