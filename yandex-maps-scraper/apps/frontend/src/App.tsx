import { Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ExportsPage } from "./pages/ExportsPage";
import { JobsPage } from "./pages/JobsPage";
import { NewJobPage } from "./pages/NewJobPage";
import { OrganizationDetailsPage } from "./pages/OrganizationDetailsPage";
import { OrganizationsPage } from "./pages/OrganizationsPage";
import { SettingsPage } from "./pages/SettingsPage";

export function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<JobsPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/jobs/new" element={<NewJobPage />} />
        <Route path="/organizations" element={<OrganizationsPage />} />
        <Route path="/organizations/:id" element={<OrganizationDetailsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/exports" element={<ExportsPage />} />
      </Routes>
    </AppShell>
  );
}

