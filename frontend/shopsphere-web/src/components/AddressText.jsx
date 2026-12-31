export default function AddressText({ address }) {
  return (
    <span>
      {address.line1}, {address.line2 && `${address.line2}, `}
      {address.city}, {address.state} {address.postalCode}, {address.country}
    </span>
  )
}
