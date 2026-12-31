import { useOutletContext } from 'react-router-dom'
import ActionList from '../../components/ActionList.jsx'

export default function IncidentActions() {
  const { incident } = useOutletContext()
  return <ActionList filters={{ incident_id: incident.id }} />
}
