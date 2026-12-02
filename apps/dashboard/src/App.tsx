import { Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/AppShell';
import { OverviewPage } from './pages/Overview';
import { AllReportsPage } from './pages/AllReports';
import { ReportDetailsPage } from './pages/ReportDetails';
import { DuplicatesPage } from './pages/Duplicates';
import { StatusManagementPage } from './pages/StatusManagement';

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<Navigate to="/overview" replace />} />
        <Route path="overview" element={<OverviewPage />} />
        <Route path="reports" element={<AllReportsPage />} />
        <Route path="reports/:reportId" element={<ReportDetailsPage />} />
        <Route path="duplicates" element={<DuplicatesPage />} />
        <Route path="status" element={<StatusManagementPage />} />
        <Route path="*" element={<Navigate to="/overview" replace />} />
      </Route>
    </Routes>
  );
}
