const date = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' })

export const formatDate = (isoDate) => date.format(new Date(isoDate))

/** INVESTIGATING becomes "Investigating", and ROLLED_BACK becomes "Rolled back". */
export function formatWord(value) {
  return value[0] + value.slice(1).toLowerCase().replaceAll('_', ' ')
}
