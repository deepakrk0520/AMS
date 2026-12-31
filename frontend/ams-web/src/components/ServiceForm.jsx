import { useAction } from '../hooks/useAction.js'
import { saveService } from '../services/serviceService.js'
import Alert from './Alert.jsx'
import FormField from './FormField.jsx'

/** Creates a service, or changes the given one. */
export default function ServiceForm({ service, onSaved }) {
  const save = useAction(async (fields) => {
    const depends_on = fields.depends_on.split(',').map((name) => name.trim()).filter(Boolean)
    onSaved(await saveService(service?.id, { ...fields, depends_on, health_url: fields.health_url || null }))
  })

  return (
    <form onSubmit={save.submit}>
      <FormField label="Name (same as the label “service” of its alerts)" name="name" defaultValue={service?.name}
        maxLength={100} required />
      <FormField label="Owner" name="owner" defaultValue={service?.owner} maxLength={100} />
      <FormField label="Description" name="description" defaultValue={service?.description} maxLength={1000} />
      <FormField label="Health URL" name="health_url" type="url" defaultValue={service?.health_url ?? ''}
        placeholder="http://api:8080/actuator/health" />
      <FormField label="Depends on (names of services, with commas)" name="depends_on"
        defaultValue={service?.depends_on.join(', ')} placeholder="postgres, redis" />
      <Alert>{save.error}</Alert>
      <button className="btn" disabled={save.pending}>Save service</button>
    </form>
  )
}
