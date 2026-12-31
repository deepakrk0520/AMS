// The backend stores plain amounts in one currency; this is the only place that names it.
const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
const date = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' })

export const formatMoney = (amount) => money.format(amount)

export const formatDate = (isoDate) => date.format(new Date(isoDate))
