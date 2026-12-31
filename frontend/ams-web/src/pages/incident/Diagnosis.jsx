import { useOutletContext } from 'react-router-dom'
import Analysis from '../../components/Analysis.jsx'
import RootCause from '../../components/RootCause.jsx'

export default function Diagnosis() {
  const { incident } = useOutletContext()
  return (
    <>
      <RootCause incidentId={incident.id} />
      {incident.analyses.length === 0
        ? <p className="status">No analysis yet. It appears here as soon as the AI backend has sent one.</p>
        : <p className="muted">The AI can be wrong. Check the evidence before you act.</p>}
      {incident.analyses.map((analysis) => <Analysis key={analysis.id} analysis={analysis} />)}
    </>
  )
}
