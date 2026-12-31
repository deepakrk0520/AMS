import { useState } from 'react'
import { useAction } from '../hooks/useAction.js'
import { useFetch } from '../hooks/useFetch.js'
import { deleteAddress, listAddresses } from '../services/customerService.js'
import AddressForm from './AddressForm.jsx'
import AddressText from './AddressText.jsx'
import Alert from './Alert.jsx'
import LoadingOrError from './LoadingOrError.jsx'

export default function AddressBook() {
  const { data: addresses, error, reload } = useFetch(listAddresses)
  const [adding, setAdding] = useState(false)
  const remove = useAction(async (id) => {
    await deleteAddress(id)
    reload()
  })

  function handleSaved() {
    setAdding(false)
    reload()
  }

  if (!addresses) return <LoadingOrError error={error} />

  return (
    <section className="panel">
      <h2>Addresses</h2>
      <Alert>{remove.error}</Alert>
      {addresses.length === 0 && <p className="muted">No addresses yet.</p>}
      <ul className="rows">
        {addresses.map(({ id, address }) => (
          <li key={id}>
            <AddressText address={address} />
            <button className="btn btn-secondary" disabled={remove.pending} onClick={() => remove.run(id)}>
              Remove
            </button>
          </li>
        ))}
      </ul>
      {adding && <AddressForm onSaved={handleSaved} />}
      {!adding && <button className="btn" onClick={() => setAdding(true)}>Add address</button>}
    </section>
  )
}
