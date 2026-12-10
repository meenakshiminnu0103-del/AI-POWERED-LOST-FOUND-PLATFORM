import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { NotificationProvider } from "@/contexts/NotificationContext";
import { LandingPage } from "@/pages/LandingPage";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "@/pages/AuthPages";
import { DashboardPage } from "@/pages/DashboardPage";
import { ReportLostPage } from "@/pages/ReportLostPage";
import { ReportFoundPage } from "@/pages/ReportFoundPage";
import { BrowseItemsPage } from "@/pages/BrowseItemsPage";
import { AIMatchesPage } from "@/pages/AIMatchesPage";
import { MyReportsPage } from "@/pages/MyReportsPage";
import { NotificationsPage } from "@/pages/NotificationsPage";
import { VerificationPage } from "@/pages/VerificationPage";
import { RecoveryPage } from "@/pages/RecoveryPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { AdminPanelPage } from "@/pages/AdminPanelPage";

function ProtectedRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm font-semibold text-slate-500">
        Loading FindIt...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <NotificationProvider>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/report-lost" element={<ProtectedRoute><ReportLostPage /></ProtectedRoute>} />
            <Route path="/report-found" element={<ProtectedRoute><ReportFoundPage /></ProtectedRoute>} />
            <Route path="/browse" element={<ProtectedRoute><BrowseItemsPage /></ProtectedRoute>} />
            <Route path="/matches" element={<ProtectedRoute><AIMatchesPage /></ProtectedRoute>} />
            <Route path="/my-reports" element={<ProtectedRoute><MyReportsPage /></ProtectedRoute>} />
            <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
            <Route path="/verify/:matchId" element={<ProtectedRoute><VerificationPage /></ProtectedRoute>} />
            <Route path="/recovery" element={<ProtectedRoute><RecoveryPage /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
            <Route
              path="/admin"
              element={
                <ProtectedRoute roles={["admin", "staff"]}>
                  <AdminPanelPage />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </NotificationProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
