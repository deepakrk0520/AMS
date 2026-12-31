import { formatWord } from './format.js'

/** Says in words what an entry of an incident's timeline means. */
export function describeEvent({ action, details }) {
  switch (action) {
    case 'incident.opened':
      return `opened the incident with severity ${formatWord(details.severity)}`
    case 'incident.updated':
      return `changed ${Object.keys(details).map((field) => field.replace('_id', '')).join(', ')}`
    case 'incident.status_changed':
      return `changed the status from ${formatWord(details.from)} to ${formatWord(details.to)}`
    case 'incident.commented':
      return 'wrote a comment'
    case 'incident.analysed':
      return 'added an analysis'
    case 'incident.action_proposed':
      return `proposed: ${details.title} (risk: ${formatWord(details.risk)})`
    case 'incident.action_blocked':
      return `proposed something forbidden: ${details.title}`
    case 'incident.action_expired':
      return `closed the proposal, because nobody decided in time: ${details.title}`
    case 'incident.action_decided':
      return `${details.status.toLowerCase()}: ${details.title}`
    case 'incident.remediation_queued':
      return `will run: ${details.command}`
    case 'incident.remediation_moved':
    case 'incident.remediation_finished':
      return `repair, now ${formatWord(details.status).toLowerCase()}`
    case 'incident.reminded':
      return 'reminded everybody that nobody is working on this'
    case 'alert.firing':
      return `reported the alert ${details.alert}`
    case 'alert.resolved':
      return `reported the end of the alert ${details.alert}`
    case 'integration.failed':
      return `could not send a message to ${details.channel}: ${details.error}`
    default:
      return action
  }
}

/** The free text that belongs to an entry, if there is one. */
export const eventText = ({ details }) => details.text || details.comment || details.summary || details.detail
