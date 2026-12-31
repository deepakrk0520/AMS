import FormField from './FormField.jsx'
import SelectField from './SelectField.jsx'
import TextArea from './TextArea.jsx'

/** The inputs that creating and editing an incident have in common. */
export default function IncidentFields({ incident }) {
  return (
    <>
      <FormField label="Title" name="title" defaultValue={incident?.title} maxLength={200} required />
      <SelectField label="Severity" name="severity" defaultValue={incident?.severity ?? 'WARNING'}>
        <option value="INFO">Info</option>
        <option value="WARNING">Warning</option>
        <option value="CRITICAL">Critical</option>
      </SelectField>
      <TextArea label="Description" name="description" defaultValue={incident?.description} />
    </>
  )
}
