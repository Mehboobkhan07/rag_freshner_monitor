import { Navigate, Route, Routes } from "react-router-dom";

import AlertsPage from "../pages/AlertsPage.jsx";
import AuthPage from "../pages/AuthPage.jsx";
import ChatPage from "../pages/ChatPage.jsx";
import DashboardPage from "../pages/DashboardPage.jsx";
import DocumentDetailPage from "../pages/DocumentDetailPage.jsx";
import DocumentsPage from "../pages/DocumentsPage.jsx";
import ReportsPage from "../pages/ReportsPage.jsx";

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/documents" element={<DocumentsPage />} />
      <Route path="/documents/:documentId" element={<DocumentDetailPage />} />
      <Route path="/alerts" element={<AlertsPage />} />
      <Route path="/reports" element={<ReportsPage />} />
      <Route path="/chat" element={<ChatPage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

