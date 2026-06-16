import { Link, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext";
import InboxPage from "./pages/InboxPage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import TaskDetailPage from "./pages/TaskDetailPage";
import IntegrationsPage from "./pages/IntegrationsPage";
import RulesPage from "./pages/RulesPage";
import NotificationsPage from "./pages/NotificationsPage";

function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen">
      {user && (
        <nav className="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-10">
          <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
            <Link to="/inbox" className="text-xl font-bold text-blue-400">
              Priora
            </Link>
            <div className="flex items-center gap-4 text-sm">
              <Link to="/inbox" className="hover:text-blue-300">
                Inbox
              </Link>
              <Link to="/settings/integrations" className="hover:text-blue-300">
                Integrations
              </Link>
              <Link to="/settings/rules" className="hover:text-blue-300">
                Rules
              </Link>
              <Link to="/settings/notifications" className="hover:text-blue-300">
                Notifications
              </Link>
              <span className="text-slate-400">{user.email}</span>
              <button
                onClick={logout}
                className="text-slate-400 hover:text-white"
              >
                Logout
              </button>
            </div>
          </div>
        </nav>
      )}
      <main className="max-w-5xl mx-auto px-4 py-6">{children}</main>
    </div>
  );
}

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="text-center py-20">Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route
        path="/inbox"
        element={
          <PrivateRoute>
            <InboxPage />
          </PrivateRoute>
        }
      />
      <Route
        path="/inbox/:id"
        element={
          <PrivateRoute>
            <TaskDetailPage />
          </PrivateRoute>
        }
      />
      <Route
        path="/settings/integrations"
        element={
          <PrivateRoute>
            <IntegrationsPage />
          </PrivateRoute>
        }
      />
      <Route
        path="/settings/rules"
        element={
          <PrivateRoute>
            <RulesPage />
          </PrivateRoute>
        }
      />
      <Route
        path="/settings/notifications"
        element={
          <PrivateRoute>
            <NotificationsPage />
          </PrivateRoute>
        }
      />
      <Route path="*" element={<Navigate to="/inbox" replace />} />
    </Routes>
  );
}
