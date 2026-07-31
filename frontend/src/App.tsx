import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import ComplaintUpload from './pages/NewComplaint';
import ComplaintDetails from './pages/ComplaintDetails';
import Complaints from './pages/Complaints';
import Settings from './pages/Settings';
import Reports from './pages/Reports';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="upload" element={<ComplaintUpload />} />
          <Route path="complaints" element={<Complaints />} />
          <Route path="complaint/:id" element={<ComplaintDetails />} />
          <Route path="reports" element={<Reports />} />
          <Route path="settings" element={<Settings />} />
        </Route>

        {/* Catch-all: redirect to dashboard */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
