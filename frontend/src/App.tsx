import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./contexts/AuthContext";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import TicketListPage from "./pages/TicketListPage";
import TicketCreatePage from "./pages/TicketCreatePage";
import TicketDetailPage from "./pages/TicketDetailPage";
import ClassificationPage from "./pages/ClassificationPage";
import MetricsPage from "./pages/MetricsPage";
import ValidationPage from "./pages/ValidationPage";
import EvaluationManualPage from "./pages/EvaluationManualPage";
import EvaluationAssistedPage from "./pages/EvaluationAssistedPage";
import ExperimentProgressPage from "./pages/ExperimentProgressPage";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route path="/tickets" element={
            <ProtectedRoute>
              <Layout><TicketListPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/tickets/new" element={
            <ProtectedRoute>
              <Layout><TicketCreatePage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/tickets/:id" element={
            <ProtectedRoute>
              <Layout><TicketDetailPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/tickets/:id/classify" element={
            <ProtectedRoute allowedRoles={["tecnico", "supervisor", "administrador"]}>
              <Layout><ClassificationPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/metrics" element={
            <ProtectedRoute allowedRoles={["tecnico", "supervisor", "administrador"]}>
              <Layout><MetricsPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/validation" element={
            <ProtectedRoute allowedRoles={["supervisor", "administrador"]}>
              <Layout><ValidationPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/evaluation/manual" element={
            <ProtectedRoute allowedRoles={["tecnico", "supervisor", "administrador"]}>
              <Layout><EvaluationManualPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/evaluation/assisted" element={
            <ProtectedRoute allowedRoles={["tecnico", "supervisor", "administrador"]}>
              <Layout><EvaluationAssistedPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/experiment/progress" element={
            <ProtectedRoute allowedRoles={["supervisor", "administrador"]}>
              <Layout><ExperimentProgressPage /></Layout>
            </ProtectedRoute>
          } />

          <Route path="/" element={<Navigate to="/tickets" replace />} />
          <Route path="*" element={<Navigate to="/tickets" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
