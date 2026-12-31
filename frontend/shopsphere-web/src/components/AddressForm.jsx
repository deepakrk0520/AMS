import { useAction } from '../hooks/useAction.js'
import { addAddress } from '../services/customerService.js'
import Alert from './Alert.jsx'
import FormField from './FormField.jsx'

/** Adds an address to the address book and hands the saved entry to onSaved. */
export default function AddressForm({ onSaved }) {
  const save = useAction(async (values) => {
    const address = await addAddress(values)
    onSaved(address)
  })

  return (
    <form onSubmit={save.submit}>
      <Alert>{save.error}</Alert>
      <FormField label="Address line 1" name="line1" autoComplete="address-line1" maxLength={200} required />
      <FormField label="Address line 2 (optional)" name="line2" autoComplete="address-line2" maxLength={200} />
      <div className="field-row">
        <FormField label="City" name="city" autoComplete="address-level2" maxLength={100} required />
        <FormField label="State" name="state" autoComplete="address-level1" maxLength={100} required />
      </div>
      <div className="field-row">
        <FormField label="Postal code" name="postalCode" autoComplete="postal-code" maxLength={20} required />
        <FormField label="Country" name="country" autoComplete="country-name" maxLength={100} required />
      </div>
      <button className="btn" disabled={save.pending}>Save address</button>
    </form>
  )
}
