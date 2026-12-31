import { useState } from 'react'
import { useAuth } from '../context/AuthContext.jsx'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { getProfile, updateProfile } from '../services/customerService.js'
import Alert from './Alert.jsx'
import FormField from './FormField.jsx'
import LoadingOrError from './LoadingOrError.jsx'
import SuccessMessage from './SuccessMessage.jsx'

export default function ProfileForm() {
  const { refreshUser } = useAuth()
  const { data: profile, error } = useFetch(getProfile)
  const [saved, setSaved] = useState(false)
  const save = useAction(async (values) => {
    setSaved(false)
    await updateProfile(values)
    await refreshUser() // the header shows the first name
    setSaved(true)
  })

  if (!profile) return <LoadingOrError error={error} />

  return (
    <form className="panel" onSubmit={save.submit}>
      <h2>Profile</h2>
      <Alert>{save.error}</Alert>
      {saved && <SuccessMessage>Profile saved.</SuccessMessage>}
      <p className="muted">{profile.email}</p>
      <div className="field-row">
        <FormField label="First name" name="firstName" defaultValue={profile.firstName} maxLength={100} required />
        <FormField label="Last name" name="lastName" defaultValue={profile.lastName} maxLength={100} required />
      </div>
      <FormField label="Phone" name="phone" type="tel" defaultValue={profile.phone} maxLength={20} />
      <button className="btn" disabled={save.pending}>Save profile</button>
    </form>
  )
}
