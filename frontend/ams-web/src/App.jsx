import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import { AuthProvider } from './context/AuthContext.jsx'
import Approvals from './pages/Approvals.jsx'
import AuditLog from './pages/AuditLog.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Incidents from './pages/Incidents.jsx'
import Integrations from './pages/Integrations.jsx'
import Login from './pages/Login.jsx'
import NewIncident from './pages/NewIncident.jsx'
import NotFound from './pages/NotFound.jsx'
import Notifications from './pages/Notifications.jsx'
import Remediation from './pages/Remediation.jsx'
import ServiceDetails from './pages/ServiceDetails.jsx'
import Services from './pages/Services.jsx'
import Diagnosis from './pages/incident/Diagnosis.jsx'
import IncidentActions from './pages/incident/IncidentActions.jsx'
import IncidentLayout from './pages/incident/IncidentLayout.jsx'
import Investigation from './pages/incident/Investigation.jsx'
import Overview from './pages/incident/Overview.jsx'
import { AdminRoute, OperatorRoute, ProtectedRoute, PublicOnlyRoute } from './routes/ProtectedRoute.jsx'

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route element={<PublicOnlyRoute />}>
          <Route path="login" element={<Login />} />
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="incidents" element={<Incidents />} />
            <Route path="incidents/:id" element={<IncidentLayout />}>
              <Route index element={<Overview />} />
              <Route path="investigation" element={<Investigation />} />
              <Route path="diagnosis" element={<Diagnosis />} />
              <Route path="actions" element={<IncidentActions />} />
            </Route>
            <Route path="services" element={<Services />} />
            <Route path="services/:id" element={<ServiceDetails />} />
            <Route path="approvals" element={<Approvals />} />
            <Route path="remediation" element={<Remediation />} />
            <Route path="notifications" element={<Notifications />} />

            <Route element={<OperatorRoute />}>
              <Route path="incidents/new" element={<NewIncident />} />
            </Route>
            <Route element={<AdminRoute />}>
              <Route path="audit" element={<AuditLog />} />
              <Route path="integrations" element={<Integrations />} />
            </Route>

            <Route path="*" element={<NotFound />} />
          </Route>
        </Route>
      </Routes>
    </AuthProvider>
  )
}
